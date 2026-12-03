"""M4a step 1: draw 100 reviews (Train + Validation only) and make two blank labelling sheets.

NOTE: rerunning overwrites the sheets and drops the English column added from Google Translate.
Run once:  python src/m4_make_label_sheets.py
Writes labels/sample_100.csv and labels/labeller_A.xlsx, labels/labeller_B.xlsx.
The two labellers fill their own sheet WITHOUT talking or seeing the other sheet.
No model output exists at this point (labels are committed before any text model runs).
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

import config as C

LABELS = {
    "L": "Late, not yet received, or delivery took too long",
    "P": "Product problem: damaged, defective, poor quality, wrong item, missing part, not as described",
    "O": "Any other complaint: seller, support, refund, invoice, packaging, price",
    "A": "Appreciation, positive: happy with product and/or delivery, recommends",
    "N": "Neutral, mixed with no clear main point, unclear or unrelated",
}
# Stratified so complaints are not too rare: 40 from 1-2 stars, 20 from 3 stars, 40 from 4-5 stars.
STRATA = {"1-2": ([1, 2], 40), "3": ([3], 20), "4-5": ([4, 5], 40)}

GLOSSARY = [
    ("atrasado / atraso", "late / delay"), ("não recebi / não chegou", "I did not receive / it did not arrive"),
    ("ainda não", "not yet"), ("prazo", "deadline, delivery time"), ("entrega / entregue", "delivery / delivered"),
    ("chegou antes do prazo", "arrived before the deadline"), ("quebrado / danificado", "broken / damaged"),
    ("defeito", "defect"), ("errado", "wrong"), ("faltando / faltou", "missing"), ("veio", "came"),
    ("produto", "product"), ("ótimo / excelente", "great / excellent"), ("recomendo", "I recommend"),
    ("péssimo / ruim", "terrible / bad"), ("loja / vendedor", "store / seller"), ("devolução / reembolso", "return / refund"),
    ("nota fiscal", "invoice"), ("bem embalado", "well packed"), ("satisfeito", "satisfied"),
]


def main():
    o = pd.read_csv(C.OUT / "orders.csv.gz")
    t = o[o["has_text"] & o["split"].isin(["train", "valid"])].drop_duplicates("review_id")
    parts = []
    for name, (stars, n) in STRATA.items():
        pool = t[t["review_score"].isin(stars)]
        parts.append(pool.sample(n, random_state=C.RANDOM_SEED).assign(stratum=name, pool_size=len(pool)))
    s = pd.concat(parts).sample(frac=1, random_state=C.RANDOM_SEED).reset_index(drop=True)
    s.insert(0, "item", range(1, len(s) + 1))
    cols = ["item", "review_id", "order_id", "split", "review_score", "stratum", "pool_size",
            "review_comment_title", "review_comment_message"]
    out = C.ROOT / "labels"
    out.mkdir(exist_ok=True)
    s[cols].to_csv(out / "sample_100.csv", index=False)

    for who in ("A", "B"):
        wb = Workbook()
        ws = wb.active
        ws.title = "Label here"
        head = ["item", "review_id", "stars", "title (PT)", "review text (PT)", "LABEL (pick)", "REASON (one line, your words)"]
        ws.append(head)
        for _, r in s.iterrows():
            ws.append([r["item"], r["review_id"], int(r["review_score"]),
                       "" if pd.isna(r["review_comment_title"]) else r["review_comment_title"],
                       r["review_comment_message"], "", ""])
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
        widths = [6, 12, 6, 18, 70, 18, 45]
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        dv = DataValidation(type="list", formula1='"' + ",".join(LABELS) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"F2:F{len(s) + 1}")
        ws.freeze_panes = "A2"

        g = wb.create_sheet("How to label")
        g.append([f"Labeller {who}. Label all 100 on your own. Do not look at the other person's sheet or talk about it."])
        g.append(["Pick ONE label: the MAIN reason the customer wrote the review. Write a one-line reason as you go."])
        g.append(["You may use a translation tool (e.g. Google Translate) to read; note that you did in AI_USE.md."])
        g.append(["Do NOT ask an AI chatbot to choose labels. Labels must be your own judgement."])
        g.append([])
        g.append(["Label", "Use it when"])
        for k, v in LABELS.items():
            g.append([k, v])
        g.append([])
        g.append(["Tie-break rules"])
        g.append(["Late AND damaged: pick the one the customer complains about most; if equal, P."])
        g.append(["Praise with a small complaint ('good product but took a while'): A if stars are 4-5, otherwise the complaint."])
        g.append(["'Not received yet' counts as L."])
        g.append([])
        g.append(["Portuguese", "English (reading aid)"])
        for pt, en in GLOSSARY:
            g.append([pt, en])
        g.column_dimensions["A"].width = 30
        g.column_dimensions["B"].width = 90
        wb.save(out / f"labeller_{who}.xlsx")
    print(s.groupby("stratum").size(), "\nsheets written to", out)


if __name__ == "__main__":
    main()
