#!/usr/bin/env python3
"""Brief YAML -> plan workbook with live formulas. Usage: build_plan.py brief.yaml out.xlsx [--draft]"""
import sys, datetime as dt
import yaml
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from validate_event import check, day

HEAD = PatternFill("solid", fgColor="1F4E78")

def safe(v):  # text from a brief must never become a formula
    return "'" + v if isinstance(v, str) and v.startswith("=") else v

def table(wb, title, header, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(header)
    for r in rows: ws.append(r)
    for c in ws[1]: c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
    for i, w in enumerate(widths): ws.column_dimensions[chr(65+i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if isinstance(c.value, (int, float)) or str(c.value).startswith("="): c.number_format = "#,##0"
    ws.freeze_panes = "A2"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.page_setup.orientation = "landscape"
    return ws

def build(b, out):
    wb = Workbook(); wb.remove(wb.active)
    s, e = day(b["start_date"]), day(b["end_date"])
    ov = [["Event", safe(f"{b['brand']} x {b['retailer']}: {b.get('tagline') or 'TBC'}")],
          ["Objective", safe(b["objective"])], ["Start", s], ["End", e],
          ["Store", safe(b["store"])], ["Address", safe(b["address"])],
          ["VND per KRW", b["fx_vnd_per_krw"]], ["Backup fee", b["backup_fee_pct"]], ["VAT", b["vat_pct"]],
          ["Forecast revenue (VND)", b.get("forecast_revenue_vnd")]]
    o = table(wb, "Overview", ["Field","Value"], ov, [26, 90])
    o["B4"].number_format = o["B5"].number_format = "dd.mm.yyyy"
    o["B9"].number_format = o["B10"].number_format = "0%"; o["B8"].number_format = "0.0"

    table(wb, "Mechanics", ["Offer","Condition","Bill (VND)","Cap/day","Gifts (SKU x qty)"],
          [[safe(m["name"]), safe(m.get("condition")), m.get("bill_vnd"), m.get("cap_per_day") or "stock",
            ", ".join(f"{x['sku']} x{x['qty']}" for x in m["gifts"])] for m in b["mechanics"]], [18,48,14,10,60])

    gifts = b["gifts"]; n = len(gifts) + 1
    rows = [[safe(g["sku"]), safe(str(g.get("barcode") or "")), safe(g.get("name")), g["type"], g["qty"], g["cost"],
             f"=E{i}*F{i}", None, f'=IF(H{i}="","",E{i}-H{i})'] for i, g in enumerate(gifts, 2)]
    rows.append(["TOTAL", None, None, None, f"=SUM(E2:E{n})", None, f"=SUM(G2:G{n})"])
    table(wb, "GWP_Tester", ["SKU","Barcode","Name","Type","Qty","Unit cost","Total (VND)","Used","Remaining"],
          rows, [16,18,60,9,8,12,14,8,11])

    costs = b["cash_costs"]; n = len(costs) + 1
    rows = [[safe(c["item"]), c["unit_cost"], c["qty"], f"=B{i}*C{i}", c.get("actual")] for i, c in enumerate(costs, 2)]
    sub, fee, tot, prod, allc = n+1, n+2, n+3, n+5, n+6
    rows += [["Subtotal", None, None, f"=SUM(D2:D{n})", f'=IF(COUNT(E2:E{n})=0,"",SUM(E2:E{n}))'],
             ["Backup fee", None, None, f"=D{sub}*Overview!B9"],
             ["C-STORE CASH, before VAT", None, None, f"=D{sub}+D{fee}"],
             ["VAT on cash", None, None, f"=D{tot}*Overview!B10"],
             ["BRAND SPONSORED (product)", None, None, f"=GWP_Tester!G{len(gifts)+2}"],
             ["CASH + PRODUCT, before VAT", None, None, f"=D{tot}+D{prod}"],
             ["Cash in KRW", None, None, f"=D{tot}/Overview!B8"],
             ["Product in KRW", None, None, f"=D{prod}/Overview!B8"],
             ["Cost / forecast revenue", None, None, f'=IF(N(Overview!B11)=0,"TBC",D{allc}/Overview!B11)']]
    w = table(wb, "Budget", ["Item","Unit cost","Qty","Planned (VND)","Actual (VND)"], rows, [34,14,8,18,18])
    w.cell(w.max_row, 4).number_format = "0.0%"
    w.cell(w.max_row+2, 1, "Actual column covers only lines entered; compare line by line until complete.")

    c = table(wb, "Content", ["Post","Date","Link / report"],
              [[p["type"], day(p["date"]) if p.get("date") else "TBC", None] for p in b["posts"]], [22,14,60])
    for r in c.iter_rows(min_row=2, min_col=2, max_col=2): r[0].number_format = "dd.mm.yyyy"
    pic = {day(p["date"]): p.get("role") for p in b.get("pic") or [] if p.get("date")}
    tasks = "Check-in/out photo; set up POSM; check PG, shelf, testers; coach PG; photos; count bills"
    o = table(wb, "Onsite", ["Date","PIC","Tasks","Bills","Notes"],
              [[s+dt.timedelta(i), safe(pic.get(s+dt.timedelta(i)) or "TBC"), tasks, None, None]
               for i in range((e-s).days+1)], [14,18,70,8,30])
    for r in o.iter_rows(min_row=2, max_col=1): r[0].number_format = "dd.mm.yyyy"
    wb.save(out)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--draft"]
    if len(args) != 2: sys.exit("usage: build_plan.py brief.yaml out.xlsx [--draft]")
    with open(args[0], encoding="utf-8") as f: brief = yaml.safe_load(f)
    errors, _ = check(brief)
    if errors and "--draft" not in sys.argv:
        sys.exit("Blocked by errors:\n  " + "\n  ".join(errors) + "\nFix them or add --draft.")
    build(brief, args[1]); print("written", args[1])
