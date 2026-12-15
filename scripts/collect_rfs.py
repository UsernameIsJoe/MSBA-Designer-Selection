"""Download public RFS candidates and related bid-page links. Never submit a request."""
from pathlib import Path
from datetime import datetime,timezone
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse,unquote
import concurrent.futures,hashlib,json,re,urllib.request
import fitz
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/processed/rfs';RAW=ROOT.parent/'rfs_download_cache';OUT.mkdir(exist_ok=True);RAW.mkdir(parents=True,exist_ok=True)
BLOCK=re.compile(r'govcb|scoutgrants|tenderimpulse|governmentbidders|govtribe|highergov|scribd|constructconnect|governmentcontracts|govwin|civiciq|massbids|bidbanana|cleat\.ai|facebook|linkedin|youtube',re.I)
DATE=re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+20\d{2}\b',re.I)
HEADING=re.compile(r'(?:^|\n)\s*REQUEST\s+FOR\s+DESIGNER\s+SERVICES[^\n]*',re.I)

class Links(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.href=None;self.text=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.href=dict(attrs).get('href');self.text=[]
    def handle_data(self,data):
        if self.href:self.text.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.href:self.links.append((self.href,' '.join(self.text)));self.href=None


def canonical(url):
    url=url.split('#')[0];url=re.sub(r'\?bidId=$','',url,flags=re.I)
    return url


def classify(text,title,url):
    first=text[:2500];matches=list(HEADING.finditer(text[:100000]));match=next((m for m in matches if re.search(r'Invitation\s*:',text[m.start():m.start()+4000],re.I)),matches[0] if matches else None)
    if re.search(r'addendum|addenda',first[:1000]+' '+unquote(url),re.I) and re.search(r'designer|design services',first+' '+title,re.I):return 'designer_addendum',match
    if re.search(r'REQUEST\s+FOR\s+OWNER.{0,5}S?\s+PROJECT\s+MANAGEMENT',first,re.I):return 'opm_not_designer',match
    if match and re.search(r'Invitation\s*:',text[match.start():match.start()+4000],re.I):return 'designer_rfs',match
    if re.search(r'legal notice|advertisement|newspaper|central register',first[:1200]+' '+unquote(url),re.I) and re.search(r'designer|design services',first,re.I):return 'designer_notice',match
    return 'supporting_or_unclassified',match


def fetch(candidate):
    url=canonical(candidate['url']);docid='rfs_'+hashlib.sha256(url.encode()).hexdigest()[:12];base=dict(doc_id=docid,url=url,title=candidate.get('title',''),discovered_from=candidate.get('discovered_from','search'),retrieved_utc=datetime.now(timezone.utc).isoformat())
    if BLOCK.search(urlparse(url).netloc):return base|dict(status='excluded_secondary_aggregator'),[]
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'MSBA-research-source-collection/1.0'})
        with urllib.request.urlopen(req,timeout=15) as response:
            content=response.read(60_000_001);redirect=response.url;ctype=response.headers.get('Content-Type','')
        if len(content)>60_000_000:raise ValueError('Download exceeds 60MB collection limit')
        base.update(final_url=redirect,bytes=len(content),sha256=hashlib.sha256(content).hexdigest())
        if content.startswith(b'%PDF'):
            with fitz.open(stream=content,filetype='pdf') as doc:
                pages=len(doc)
                text='\n'.join(page.get_text() for page in doc)
            category,heading=classify(text,base['title'],url)
            # Save original PDF bytes exactly. Unsupported files remain in the access log only.
            keep=category in {'designer_rfs','designer_addendum','designer_notice'}
            if keep:
                pdf=RAW/(docid+'.pdf');pdf.write_bytes(content)
                # Text is for inspection and date/location matching, not a model input.
                (OUT/(docid+'.txt')).write_text(text)
            header=text[heading.start():heading.start()+1800] if heading else text[:1800]
            dates=list(dict.fromkeys(' '.join(d.split()) for d in DATE.findall(header)))
            version='draft_or_review_flag' if re.search(r'draft|redline|for.district.review',unquote(url),re.I) or re.search(r'\bDRAFT\b',header[:500]) else ('filename_final_flag' if re.search('final|approved',unquote(url),re.I) else 'issue_version_unverified')
            return base|dict(status='downloaded' if keep else 'inspected_not_saved',category=category,pages=pages,original_filename=pdf.name if keep else '',date_candidates=' | '.join(dates),version_status=version,header_excerpt=header[:1800],text_chars=len(text)),[]
        parser=Links();html=content.decode('utf-8',errors='replace');parser.feed(html)
        links=[]
        for href,label in parser.links:
            value=label+' '+unquote(href)
            if re.search(r'designer|design services|rfs|addend',value,re.I) and not re.search(r'owner.?s.project|\bOPM\b|application|contract|insurance|certification|hub|procedures|brochure|plan.holder|bid.holder',value,re.I):
                u=canonical(urljoin(redirect,href))
                if u.startswith('http') and not BLOCK.search(urlparse(u).netloc):links.append(dict(url=u,title=label or base['title'],discovered_from=url))
        # Keep short HTML metadata, never mistake an advertisement page for a full RFS.
        return base|dict(status='html_index',category='index_or_notice',related_links=len(links)),links
    except Exception as exc:return base|dict(status='access_failed',error=f'{type(exc).__name__}: {exc}'),[]


def main():
    seeds=json.loads((ROOT/'data/reference/rfs/download_seeds.json').read_text())
    extra=ROOT/'data/reference/rfs/extra_seeds.json'
    if extra.exists():seeds+=json.loads(extra.read_text())
    log=OUT/'access_log.json'
    records=json.loads(log.read_text()) if log.exists() else []
    # Resume confirmed accesses; preserve failures rather than repeatedly probing a wall.
    seen={canonical(r['url']) for r in records};queue=seeds
    # Recover links from completed HTML index pages on resume if not already attempted.
    indexes=[r for r in records if r.get('status')=='html_index']
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for _,links in pool.map(fetch,indexes):queue.extend(links)
    for depth in range(3):
        current=[]
        for item in queue:
            u=canonical(item['url'])
            if u not in seen:seen.add(u);current.append(item)
        if not current:break
        queue=[]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futures=[pool.submit(fetch,item) for item in current]
            for future in concurrent.futures.as_completed(futures):
                rec,links=future.result();records.append(rec);queue.extend(links)
                log.write_text(json.dumps(records,indent=2)+'\n')
        print('depth',depth,'attempted',len(current),'saved',sum(r.get('status')=='downloaded' for r in records),'next',len(queue),flush=True)
    saved=[r for r in records if r.get('status')=='downloaded']
    def csv_rows(rows):
        return [{k:re.sub(r'\s+',' ',v).strip() if isinstance(v,str) else v for k,v in row.items()} for row in rows]
    pd.DataFrame(csv_rows(saved)).to_csv(OUT/'documents.csv',index=False)
    pd.DataFrame(csv_rows(records)).drop(columns=['header_excerpt'],errors='ignore').to_csv(OUT/'access_log.csv',index=False)
    print(pd.DataFrame(saved)[['doc_id','category','pages','bytes','date_candidates','version_status','title']].to_string(index=False),flush=True)
if __name__=='__main__':main()
