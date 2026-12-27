"""Multi-sheet Excel report generator (CA & Owner ready) with dynamic openpyxl formulas."""

from __future__ import annotations

import io
from datetime import date
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

import db

HEADER_FILL = PatternFill("solid", fgColor="E5E7EB")
SUB_FILL = PatternFill("solid", fgColor="FEF9C3")
TOTAL_FILL = PatternFill("solid", fgColor="F3F4F6")
WARN_FILL = PatternFill("solid", fgColor="FEF3C7")
DANGER_FILL = PatternFill("solid", fgColor="FEE2E2")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="1F2937")
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="1F2937")
BOLD_FONT = Font(name="Calibri", size=11, bold=True, color="1F2937")
NORM_FONT = Font(name="Calibri", size=10, color="1E293B")
THIN_SIDE = Side(style="thin", color="CBD5E1")
BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

INR_FMT = '₹#,##0.00'
INR_INT_FMT = '₹#,##0'
PCT_FMT = '0.0%'


def _style_header(ws, row_idx: int, col_count: int) -> None:
    for c in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row_idx].height = 24


def _autofit(ws, min_w: int = 10, max_w: int = 38) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = cell.value
            if val is None or (isinstance(val, str) and val.startswith("=")):
                continue
            max_len = max(max_len, len(str(val)))
        ws.column_dimensions[col_letter].width = max(min_w, min(max_w, max_len + 4))


def generate_business_excel(
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: str | None = None,
) -> bytes:
    """Build a complete multi-sheet Excel workbook with dynamic formulas and return bytes."""
    settings = db.get_settings(db_path)
    shop_name = settings.get("shop_name") or "My Shop"
    gstin = settings.get("gstin") or ""
    period_label = f"{start_date or 'Start'} to {end_date or date.today().isoformat()}"

    sales_df = db.get_sales_df(start_date, end_date, db_path=db_path)
    sale_items_df = db.get_sale_items_df(start_date, end_date, db_path=db_path)
    purchases_df = db.get_purchases_df(start_date, end_date, db_path=db_path)
    expenses_df = db.get_expenses_df(start_date, end_date, db_path=db_path)
    products_df = db.list_products(db_path=db_path)
    cust_bal_df = db.get_party_balances("customer", db_path=db_path)
    supp_bal_df = db.get_party_balances("supplier", db_path=db_path)

    wb = openpyxl.Workbook()

    # ── 1. SALES REGISTER ────────────────────────────────────────────────────
    ws_sales = wb.active
    ws_sales.title = "Sales Register"
    s_headers = [
        "Invoice No", "Date", "Customer", "Phone", "Payment Mode",
        "Subtotal", "Discount", "CGST", "SGST", "IGST",
        "Total Bill", "Paid", "Due (Udhar)", "Cost", "Gross Profit",
    ]
    ws_sales.append(s_headers)
    _style_header(ws_sales, 1, len(s_headers))

    if not sales_df.empty:
        for _, r in sales_df.iterrows():
            ws_sales.append([
                r["invoice_no"], r["sale_date"], r["customer_name"], r["customer_phone"],
                r["payment_mode"], float(r["subtotal"]), float(r["discount_amount"]),
                float(r["cgst_amount"]), float(r["sgst_amount"]), float(r["igst_amount"]),
                float(r["total_amount"]), float(r["paid_amount"]), float(r["due_amount"]),
                float(r["total_cost"]), float(r["gross_profit"]),
            ])
        last_s_row = ws_sales.max_row
        for r_i in range(2, last_s_row + 1):
            for c_i in range(6, 16):
                cell = ws_sales.cell(r_i, c_i)
                cell.number_format = INR_FMT
                cell.border = BORDER
            for c_i in range(1, 6):
                ws_sales.cell(r_i, c_i).border = BORDER
        tot_r = last_s_row + 1
        ws_sales.cell(tot_r, 1, "TOTAL").font = BOLD_FONT
        for c_i in range(6, 16):
            cl = get_column_letter(c_i)
            cell = ws_sales.cell(tot_r, c_i, f"=SUM({cl}2:{cl}{last_s_row})")
            cell.font = BOLD_FONT
            cell.fill = TOTAL_FILL
            cell.number_format = INR_FMT
            cell.border = BORDER
    else:
        last_s_row = 1
    ws_sales.freeze_panes = "A2"
    _autofit(ws_sales)

    # ── 2. STOCK VALUATION ───────────────────────────────────────────────────
    ws_stock = wb.create_sheet("Stock Valuation")
    st_headers = [
        "Item Name", "SKU", "Category", "Unit", "Cost Price", "Selling Price",
        "Current Stock", "Low Limit", "GST %", "HSN", "Stock Value", "Status",
    ]
    ws_stock.append(st_headers)
    _style_header(ws_stock, 1, len(st_headers))

    if not products_df.empty:
        for idx, (_, p) in enumerate(products_df.iterrows(), start=2):
            qty = float(p["stock_qty"])
            low = float(p["low_stock_limit"])
            status_formula = f'=IF(G{idx}<=0,"OUT OF STOCK",IF(G{idx}<=H{idx},"LOW STOCK","OK"))'
            ws_stock.append([
                p["name"], p["sku"], p["category"], p["unit"],
                float(p["cost_price"]), float(p["selling_price"]),
                qty, low, float(p["gst_rate"]), p["hsn_code"],
                f"=E{idx}*G{idx}", status_formula,
            ])
            for c_i in (5, 6, 11):
                ws_stock.cell(idx, c_i).number_format = INR_FMT
            for c_i in range(1, 13):
                ws_stock.cell(idx, c_i).border = BORDER
            if qty <= 0:
                ws_stock.cell(idx, 12).fill = DANGER_FILL
            elif qty <= low:
                ws_stock.cell(idx, 12).fill = WARN_FILL
        last_st_row = ws_stock.max_row
        tot_r = last_st_row + 1
        ws_stock.cell(tot_r, 1, "TOTAL STOCK VALUE").font = BOLD_FONT
        cell = ws_stock.cell(tot_r, 11, f"=SUM(K2:K{last_st_row})")
        cell.font = BOLD_FONT
        cell.fill = TOTAL_FILL
        cell.number_format = INR_FMT
        cell.border = BORDER
    else:
        last_st_row = 1
    ws_stock.freeze_panes = "A2"
    _autofit(ws_stock)

    # ── 3. PURCHASE REGISTER ─────────────────────────────────────────────────
    ws_pur = wb.create_sheet("Purchases")
    p_headers = [
        "Bill No", "Supplier Bill", "Date", "Supplier", "Payment Mode",
        "Subtotal", "GST", "Total", "Paid", "Due (Payable)",
    ]
    ws_pur.append(p_headers)
    _style_header(ws_pur, 1, len(p_headers))
    if not purchases_df.empty:
        for _, r in purchases_df.iterrows():
            ws_pur.append([
                r["bill_no"], r["supplier_bill_no"], r["purchase_date"], r["supplier_name"],
                r["payment_mode"], float(r["subtotal"]), float(r["gst_amount"]),
                float(r["total_amount"]), float(r["paid_amount"]), float(r["due_amount"]),
            ])
        last_p_row = ws_pur.max_row
        for r_i in range(2, last_p_row + 1):
            for c_i in range(6, 11):
                ws_pur.cell(r_i, c_i).number_format = INR_FMT
                ws_pur.cell(r_i, c_i).border = BORDER
            for c_i in range(1, 6):
                ws_pur.cell(r_i, c_i).border = BORDER
        tot_r = last_p_row + 1
        ws_pur.cell(tot_r, 1, "TOTAL").font = BOLD_FONT
        for c_i in range(6, 11):
            cl = get_column_letter(c_i)
            cell = ws_pur.cell(tot_r, c_i, f"=SUM({cl}2:{cl}{last_p_row})")
            cell.font = BOLD_FONT
            cell.fill = TOTAL_FILL
            cell.number_format = INR_FMT
            cell.border = BORDER
    else:
        last_p_row = 1
    ws_pur.freeze_panes = "A2"
    _autofit(ws_pur)

    # ── 4. UDHAR / PARTY BALANCES ────────────────────────────────────────────
    ws_khata = wb.create_sheet("Party Khata (Udhar)")
    k_headers = ["Type", "Party Name", "Phone", "GSTIN", "Opening Bal", "Total Business", "Bills Due", "Payments Settled", "Current Balance"]
    ws_khata.append(k_headers)
    _style_header(ws_khata, 1, len(k_headers))

    for label, df_b in [("Customer (Lena Hai)", cust_bal_df), ("Supplier (Dena Hai)", supp_bal_df)]:
        if df_b.empty:
            continue
        for _, r in df_b.iterrows():
            r_i = ws_khata.max_row + 1
            ws_khata.append([
                label, r["name"], r["phone"], r["gstin"],
                float(r["opening_balance"]), float(r["total_business"]),
                float(r["credit_from_bills"]), float(r["payments_settled"]),
                f"=E{r_i}+G{r_i}-H{r_i}",
            ])
            for c_i in range(5, 10):
                ws_khata.cell(r_i, c_i).number_format = INR_FMT
                ws_khata.cell(r_i, c_i).border = BORDER
            for c_i in range(1, 5):
                ws_khata.cell(r_i, c_i).border = BORDER
    ws_khata.freeze_panes = "A2"
    _autofit(ws_khata)

    # ── 5. EXPENSES ──────────────────────────────────────────────────────────
    ws_exp = wb.create_sheet("Expenses (Kharcha)")
    e_headers = ["Date", "Category", "Payment Mode", "Description", "Amount"]
    ws_exp.append(e_headers)
    _style_header(ws_exp, 1, len(e_headers))
    if not expenses_df.empty:
        for _, r in expenses_df.iterrows():
            ws_exp.append([
                r["expense_date"], r["category"], r["payment_mode"],
                r["description"], float(r["amount"]),
            ])
        last_e_row = ws_exp.max_row
        for r_i in range(2, last_e_row + 1):
            ws_exp.cell(r_i, 5).number_format = INR_FMT
            for c_i in range(1, 6):
                ws_exp.cell(r_i, c_i).border = BORDER
        tot_r = last_e_row + 1
        ws_exp.cell(tot_r, 1, "TOTAL EXPENSES").font = BOLD_FONT
        cell = ws_exp.cell(tot_r, 5, f"=SUM(E2:E{last_e_row})")
        cell.font = BOLD_FONT
        cell.fill = TOTAL_FILL
        cell.number_format = INR_FMT
        cell.border = BORDER
    else:
        last_e_row = 1
    ws_exp.freeze_panes = "A2"
    _autofit(ws_exp)

    # ── 6. GST SUMMARY (GSTR-1 STYLE) ────────────────────────────────────────
    ws_gst = wb.create_sheet("GST Summary")
    g_headers = ["GST Rate (%)", "HSN Code", "Taxable Value", "CGST", "SGST", "IGST", "Total GST", "Invoice Value"]
    ws_gst.append(g_headers)
    _style_header(ws_gst, 1, len(g_headers))

    if not sale_items_df.empty:
        df_g = sale_items_df.copy()
        df_g["cgst"] = df_g.apply(lambda r: 0.0 if r["supply_type"] == "inter" else round(float(r["gst_amount"]) / 2, 2), axis=1)
        df_g["sgst"] = df_g.apply(lambda r: 0.0 if r["supply_type"] == "inter" else round(float(r["gst_amount"]) - r["cgst"], 2), axis=1)
        df_g["igst"] = df_g.apply(lambda r: float(r["gst_amount"]) if r["supply_type"] == "inter" else 0.0, axis=1)
        grouped = (
            df_g.groupby(["gst_rate", "hsn_code"], dropna=False)
            .agg(taxable=("taxable_amount", "sum"), cgst=("cgst", "sum"), sgst=("sgst", "sum"), igst=("igst", "sum"))
            .reset_index()
        )
        for idx, (_, r) in enumerate(grouped.iterrows(), start=2):
            ws_gst.append([
                float(r["gst_rate"]), str(r["hsn_code"] or "-"),
                round(float(r["taxable"]), 2), round(float(r["cgst"]), 2),
                round(float(r["sgst"]), 2), round(float(r["igst"]), 2),
                f"=D{idx}+E{idx}+F{idx}", f"=C{idx}+G{idx}",
            ])
            for c_i in range(3, 9):
                ws_gst.cell(idx, c_i).number_format = INR_FMT
                ws_gst.cell(idx, c_i).border = BORDER
            ws_gst.cell(idx, 1).border = BORDER
            ws_gst.cell(idx, 2).border = BORDER
        last_g_row = ws_gst.max_row
        tot_r = last_g_row + 1
        ws_gst.cell(tot_r, 1, "TOTAL").font = BOLD_FONT
        for c_i in range(3, 9):
            cl = get_column_letter(c_i)
            cell = ws_gst.cell(tot_r, c_i, f"=SUM({cl}2:{cl}{last_g_row})")
            cell.font = BOLD_FONT
            cell.fill = TOTAL_FILL
            cell.number_format = INR_FMT
            cell.border = BORDER
    ws_gst.freeze_panes = "A2"
    _autofit(ws_gst)

    # ── 7. DYNAMIC EXECUTIVE SUMMARY (FIRST SHEET) ───────────────────────────
    ws_sum = wb.create_sheet("Summary", 0)
    ws_sum.merge_cells("A1:D1")
    ws_sum["A1"] = f"{shop_name} — Business Summary"
    ws_sum["A1"].font = TITLE_FONT
    ws_sum["A2"] = f"Period: {period_label}" + (f"  |  GSTIN: {gstin}" if gstin else "")
    ws_sum["A2"].font = Font(name="Calibri", size=11, color="475569")

    ws_sum.append([])
    ws_sum.append(["Metric", "Value", "Formula / Source"])
    _style_header(ws_sum, 4, 3)

    s_tot_f = f"=SUM('Sales Register'!K2:K{last_s_row})" if last_s_row >= 2 else 0
    s_due_f = f"=SUM('Sales Register'!M2:M{last_s_row})" if last_s_row >= 2 else 0
    s_gp_f = f"=SUM('Sales Register'!O2:O{last_s_row})" if last_s_row >= 2 else 0
    s_cnt_f = f"=COUNTA('Sales Register'!A2:A{last_s_row})" if last_s_row >= 2 else 0
    p_tot_f = f"=SUM('Purchases'!H2:H{last_p_row})" if last_p_row >= 2 else 0
    e_tot_f = f"=SUM('Expenses (Kharcha)'!E2:E{last_e_row})" if last_e_row >= 2 else 0
    st_val_f = f"=SUM('Stock Valuation'!K2:K{last_st_row})" if last_st_row >= 2 else 0
    cust_due_f = '=SUMIF(\'Party Khata (Udhar)\'!A:A,"Customer (Lena Hai)",\'Party Khata (Udhar)\'!I:I)'
    supp_due_f = '=SUMIF(\'Party Khata (Udhar)\'!A:A,"Supplier (Dena Hai)",\'Party Khata (Udhar)\'!I:I)'

    metrics: list[tuple[str, Any, str, str]] = [
        ("Total Sales (Bills incl. GST)", s_tot_f, "Sales Register", INR_FMT),
        ("Number of Bills", s_cnt_f, "Sales Register", "#,##0"),
        ("Gross Profit (Ex-GST Sales − COGS)", s_gp_f, "Sales Register", INR_FMT),
        ("Total Daily Expenses (Kharcha)", e_tot_f, "Expenses (Kharcha)", INR_FMT),
        ("Net Profit (Gross Profit − Expenses)", "=B7-B8", "Calculated", INR_FMT),
        ("Pending Udhar from Bills in Period", s_due_f, "Sales Register", INR_FMT),
        ("Total Purchases (Stock In)", p_tot_f, "Purchases", INR_FMT),
        ("Current Stock Value (at Cost)", st_val_f, "Stock Valuation", INR_FMT),
        ("Total To Collect (All Customer Udhar)", cust_due_f, "Party Khata (Udhar)", INR_FMT),
        ("Total To Pay (All Supplier Dues)", supp_due_f, "Party Khata (Udhar)", INR_FMT),
    ]

    for i, (label, formula, src, nfmt) in enumerate(metrics, start=5):
        ws_sum.cell(i, 1, label).font = BOLD_FONT if "Net Profit" in label or "Total Sales" in label else NORM_FONT
        val_cell = ws_sum.cell(i, 2, formula)
        val_cell.number_format = nfmt
        val_cell.font = BOLD_FONT
        ws_sum.cell(i, 3, src).font = Font(name="Calibri", size=10, color="64748B")
        for c_i in range(1, 4):
            ws_sum.cell(i, c_i).border = BORDER
            if "Net Profit" in label or "Total Sales" in label:
                ws_sum.cell(i, c_i).fill = SUB_FILL

    _autofit(ws_sum, min_w=16, max_w=46)
    ws_sum.column_dimensions["A"].width = 40
    ws_sum.column_dimensions["B"].width = 22
    ws_sum.column_dimensions["C"].width = 22

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()
