"""Extract project columns from the five saved MSBA schematic PDFs.

Requires the optional research dependencies. Historical PDFs have no board dates.
"""
import re
import sys
from pathlib import Path

import fitz
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.processing.names import resolve_firm


def clean(value):
    return re.sub(r"\s+", " ", value or "").strip()


def parse_page(page, path, page_number):
    records = []
    words = page.get_text("words")
    for table_object in page.find_tables().tables:
        table = table_object.extract()

        def find_row(label):
            return next(
                (i for i, row in enumerate(table)
                 if any(str(value or "").strip().startswith(label) for value in row[:4])),
                None,
            )

        district_idx = find_row("District")
        required = ["District", "School Name", "Designer", "Total Project Budget"]
        if any(find_row(label) is None for label in required):
            continue
        districts = table[district_idx]
        school_idx = find_row("School Name")
        for col in range(4, len(districts)):
            if not districts[col] or not table[school_idx][col]:
                continue
            if "TOTAL" in districts[col].upper():
                continue

            def cell(label):
                row_idx = find_row(label)
                if row_idx is None:
                    return ""
                # Budget rows sometimes merge four adjacent project cells.
                # Use the district header's x bounds and the row label's y bounds.
                column_box = table_object.rows[district_idx].cells[col]
                label_box = next(box for box in table_object.rows[row_idx].cells[:4] if box is not None)
                if column_box is None:
                    return clean(table[row_idx][col])
                hits = [
                    word for word in words
                    if column_box[0] <= (word[0] + word[2]) / 2 < column_box[2]
                    and label_box[1] <= (word[1] + word[3]) / 2 < label_box[3]
                ]
                hits.sort(key=lambda word: (round(word[1], 1), word[0]))
                return clean(" ".join(word[4] for word in hits))

            budget = cell("Total Project Budget")
            if not re.fullmatch(r"\$[\d,]+", budget):
                raise ValueError(f"Invalid budget in {path.name}, page {page_number}, column {col - 3}: {budget!r}")
            designer = cell("Designer")
            records.append(dict(
                cost_id=f"{path.stem}:p{page_number}:c{col - 3}",
                source_file=path.name, page=page_number, column=col - 3,
                district=clean(districts[col]), school=cell("School Name"), designer=designer,
                firm_id=resolve_firm(designer).firm_id,
                total_project_budget=float(budget.replace("$", "").replace(",", "")),
                board_month=cell("Date Board Approved"),
                construction_month=cell("Assumed Start of Construction"),
            ))
    return records


def main():
    records, audit = [], []
    for path in sorted((ROOT / "data/raw/costs").glob("*.pdf")):
        with fitz.open(path) as document:
            for page_number, page in enumerate(document, 1):
                rows = parse_page(page, path, page_number)
                records.extend(rows)
                audit.append(dict(source_file=path.name, page=page_number, projects=len(rows)))
    result = pd.DataFrame(records)
    aliases = pd.read_csv(ROOT / "data/reference/cost_designer_aliases.csv")
    for alias in aliases.itertuples():
        result.loc[result.designer.eq(alias.designer), "firm_id"] = alias.firm_id
    result.to_csv(ROOT / "data/processed/schematic_project_budgets.csv", index=False)
    pd.DataFrame(audit).to_csv(ROOT / "data/processed/budget_parse_audit.csv", index=False)
    print(pd.DataFrame(audit).groupby("source_file").projects.sum().to_string())
    print("total", len(records))


if __name__ == "__main__":
    main()
