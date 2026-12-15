"""Deduplicate collected originals, extract main-RFS reading copies and map coverage."""
from pathlib import Path
import json,re,hashlib,shutil
import fitz,pandas as pd
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/processed/rfs';RAW=ROOT.parent/'rfs_download_cache';ORIGINALS=ROOT.parent/'rfs_originals';CORE=ROOT/'data/reference/rfs/core'
CORE.mkdir(exist_ok=True);ORIGINALS.mkdir(exist_ok=True)

def slug(text):return re.sub(r'[^a-zA-Z0-9]+','_',text).strip('_')

def tokens(text):
    text=re.sub(r'[^a-z0-9 ]',' ',str(text).lower())
    stop=set('school schools elementary middle high regional vocational technical sr jr es ms hs rd rsd rvt rvtsd project of city town ma new'.split())
    return {t for t in text.split() if len(t)>1 and t not in stop}


def page_range(pages,category):
    if category!='designer_rfs':return 0,len(pages)-1,'full addendum/notice'
    joined='\n'.join(pages);inv=re.search(r'Invitation\s*:',joined,re.I)
    if inv:
        headings=list(re.finditer(r'(?:^|\n)\s*REQUEST\s+FOR\s+DESIGNER\s+SERVICES',joined[:inv.start()],re.I))
        start_char=headings[-1].start() if headings else inv.start()
        start=0
        total=0
        for i,p in enumerate(pages):
            if total+len(p)>=start_char:start=i;break
            total+=len(p)+1
    else:start=0
    for i in range(start,min(len(pages),start+30)):
        if re.search(r'End\s+of\s+(?:the\s+)?Request\s+for\s+(?:Designer\s+)?Services',pages[i],re.I):return start,i,'end-of-RFS marker'
    # If no end marker is present preserve the complete source, rather than silently truncate.
    return 0,len(pages)-1,'full original; core boundary unresolved'


def main():
    records=json.loads((OUT/'access_log.json').read_text());reviews=json.loads((ROOT/'data/reference/rfs/reviewed_documents.json').read_text())
    saved=[r for r in records if r.get('status')=='downloaded'];groups={}
    for r in saved:groups.setdefault(r['sha256'],[]).append(r)
    cases=pd.read_csv(ROOT/'data/processed/alias_sensitivity/rebuilt_model_frame.csv').drop_duplicates('selection_id')
    output=[];aliases=[]
    for sha,group in groups.items():
        review_id=next((r['doc_id'] for r in group if r['doc_id'] in reviews),None)
        if review_id is None:raise ValueError('Unreviewed document: '+str([r['doc_id'] for r in group]))
        review=reviews[review_id]
        if 'exclude_reason' in review:continue
        r=next(x for x in group if x['doc_id']==review_id)
        src=RAW/(r['doc_id']+'.pdf')
        if not src.exists():src=ORIGINALS/(r['doc_id']+'.pdf')
        content=src.read_bytes()
        if hashlib.sha256(content).hexdigest()!=sha:raise ValueError('Source hash mismatch')
        (ORIGINALS/(r['doc_id']+'.pdf')).write_bytes(content)
        with fitz.open(stream=content,filetype='pdf') as doc:
            texts=[p.get_text() for p in doc];start,end,boundary=page_range(texts,r['category'])
            dest=CORE/(r['doc_id']+'.pdf')
            copy=fitz.open();copy.insert_pdf(doc,from_page=start,to_page=end);copy.save(dest,garbage=4,deflate=True);copy.close()
        coretext='\n'.join(line.rstrip() for line in '\n'.join(texts[start:end+1]).splitlines()).rstrip()+'\n';(CORE/(r['doc_id']+'.txt')).write_text(coretext)
        # Link names independently of search-query hints. Date gates prevent reprocurement confusion.
        wanted=tokens(review['project']);matches=[]
        for c in cases.itertuples():
            actual=tokens(c.school_name)
            if not wanted or not actual:continue
            overlap=len(wanted&actual)/max(1,min(len(wanted),len(actual)))
            district_match=bool(tokens(review['district'])&tokens(c.district))
            if overlap>=.8 and (district_match or len(wanted&actual)>=2):
                if review['document_date']:
                    gap=(pd.Timestamp(c.selection_date)-pd.Timestamp(review['document_date'])).days
                    if not 0<gap<=550:continue
                matches.append(c)
        if review['document_date'] and matches:
            closest=min((pd.Timestamp(c.selection_date)-pd.Timestamp(review['document_date'])).days for c in matches)
            matches=[c for c in matches if (pd.Timestamp(c.selection_date)-pd.Timestamp(review['document_date'])).days==closest]
        version=r['version_status']
        header=r.get('header_excerpt','')
        if '20XX' in header or re.search(r'draft|redline|for.district.review',r['url'],re.I):version='draft/review/placeholder flag; not cleared for modeling'
        row=dict(doc_id=r['doc_id'],project=review['project'],district=review['district'],category=r['category'],document_date=review['document_date'],date_basis='reviewed document heading' if review['document_date'] else 'unresolved; no date inferred from URL',version_status=version,publication_verified=False,model_ready=False,source_url=r['url'],source_sha256=sha,source_pages=r['pages'],source_bytes=r['bytes'],core_path=str((CORE/(r['doc_id']+'.txt')).relative_to(ROOT)),core_pdf_cache=str(dest.relative_to(ROOT)),core_start_page=start+1,core_end_page=end+1,core_boundary=boundary,core_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),core_text_sha256=hashlib.sha256((CORE/(r['doc_id']+'.txt')).read_bytes()).hexdigest(),review_basis=review.get('review_basis','downloaded heading text'),selection_id=matches[0].selection_id if len(matches)==1 else '',selection_date=matches[0].selection_date if len(matches)==1 else '',link_status='provisional name/date link; review before modeling' if len(matches)==1 else ('multiple possible cases; unresolved' if matches else 'outside/unmatched current evaluation sample'),original_archive_path='Originals/'+slug(review['district'])+'/'+slug(review['project'])+'_'+(review['document_date'] or 'undated')+'__'+r['doc_id']+'.pdf')
        output.append(row)
        for alias in group:aliases.append(dict(doc_id=r['doc_id'],retrieved_doc_id=alias['doc_id'],source_url=alias['url'],source_sha256=sha,duplicate_bytes=alias['doc_id']!=r['doc_id']))
    catalog=pd.DataFrame(output);catalog.to_csv(OUT/'catalog.csv',index=False);pd.DataFrame(aliases).to_csv(OUT/'source_aliases.csv',index=False)
    coverage=cases[['selection_id','selection_date','selection_year','district','school_name']].copy()
    for index,c in coverage.iterrows():
        d=catalog.loc[catalog.selection_id.eq(c.selection_id)]
        full=d.loc[d.category.eq('designer_rfs')]
        state='rfs_found_version_unverified' if len(full) else ('addendum_or_notice_only' if len(d) else 'not_obtained')
        if str(c.school_name)=='Tuesday':state='malformed_case_label_needs_review'
        coverage.loc[index,'collection_status']=state;coverage.loc[index,'rfs_documents']=len(full);coverage.loc[index,'supporting_documents']=len(d)-len(full)
    coverage.to_csv(OUT/'case_coverage.csv',index=False)
    summary=dict(as_of='2026-12-15',searched_case_labels=272,evaluation_cases=len(cases),source_attempts=len(records),downloaded_urls=len(saved),unique_saved_source_hashes=len(groups),catalog_documents=len(catalog),categories=catalog.category.value_counts().to_dict(),projects=catalog[['district','project']].drop_duplicates().shape[0],cases_with_rfs=int(coverage.rfs_documents.gt(0).sum()),recent_cases_with_rfs=int(coverage.loc[coverage.selection_year.ge(2019)].rfs_documents.gt(0).sum()),status_counts=coverage.collection_status.value_counts().to_dict(),source_access_counts=pd.Series([r.get('status') for r in records]).value_counts().to_dict(),originals_bytes=int(catalog.source_bytes.sum()),core_bytes=int(sum(Path(ROOT/p).stat().st_size for p in catalog.core_pdf_cache)),model_ready_documents=0)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
    print(catalog[['doc_id','project','category','document_date','selection_date']].to_string(index=False))
if __name__=='__main__':main()
