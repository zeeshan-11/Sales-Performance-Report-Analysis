"""Formatting, Indian FY, GST, WhatsApp link, and printable receipt helpers."""

from __future__ import annotations

import hashlib
import html
import re
from datetime import date, datetime
from typing import Any
from urllib.parse import quote


INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu & Kashmir",
    "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Madhya Pradesh", "Maharashtra",
    "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh",
    "Uttarakhand", "West Bengal",
]

UNITS = ["pcs", "kg", "g", "litre", "ml", "packet", "box", "dozen", "bottle", "meter", "set"]
GST_SLABS = [0, 5, 12, 18, 28]
PAYMENT_MODES = ["Cash", "UPI", "Card", "Bank Transfer", "Udhar", "Split"]
EXPENSE_CATEGORIES = [
    "Shop Rent",
    "Electricity",
    "Staff Salary",
    "Transport / Bhada",
    "Packaging",
    "Tea / Refreshments",
    "Phone / Internet",
    "Marketing",
    "Repair / Maintenance",
    "Miscellaneous",
]
PRODUCT_CATEGORIES = [
    "Electrical",
    "Electronics & Accessories",
    "Home Appliances",
    "Kitchen & Grocery",
    "Hardware & Tools",
    "Clothing & Apparel",
    "Stationery",
    "Personal Care",
    "General",
]


def format_inr(value: float | int | None, decimals: int = 0) -> str:
    """Format a number in Indian numbering style, e.g. ₹1,25,000 or ₹12,34,567.50."""
    if value is None:
        return "₹0"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "₹0"

    sign = "-" if num < 0 else ""
    num = abs(num)

    if decimals > 0:
        formatted = f"{num:.{decimals}f}"
        int_part, dec_part = formatted.split(".")
        dec_str = f".{dec_part}"
        if int_part == "0" and set(dec_part) == {"0"}:
            sign = ""
    else:
        int_part = f"{round(num):.0f}"
        dec_str = ""
        if int_part == "0":
            sign = ""

    if len(int_part) <= 3:
        grouped = int_part
    else:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        grouped = ",".join(reversed(groups)) + "," + last3

    return f"{sign}₹{grouped}{dec_str}"


def format_inr_short(value: float | int | None) -> str:
    """Format compact Indian units: ₹450, ₹12.4K, ₹3.2L, ₹1.5Cr."""
    if value is None:
        return "₹0"
    num = float(value)
    sign = "-" if num < 0 else ""
    a = abs(num)
    if a >= 1e7:
        return f"{sign}₹{a / 1e7:.2f}Cr"
    if a >= 1e5:
        return f"{sign}₹{a / 1e5:.2f}L"
    if a >= 1e3:
        return f"{sign}₹{a / 1e3:.1f}K"
    return f"{sign}₹{a:.0f}"


def fmt_date(d: str | date | datetime | None) -> str:
    """Format ISO date as DD-MM-YYYY for Indian users."""
    if not d:
        return ""
    if isinstance(d, (date, datetime)):
        return d.strftime("%d-%m-%Y")
    try:
        return datetime.strptime(str(d)[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
    except ValueError:
        return str(d)


def get_financial_year(d: date | None = None) -> tuple[str, date, date]:
    """Return Indian Financial Year label and start/end dates (Apr 1 – Mar 31)."""
    ref = d or date.today()
    start_year = ref.year if ref.month >= 4 else ref.year - 1
    end_year = start_year + 1
    label = f"FY {start_year}-{str(end_year)[-2:]}"
    return label, date(start_year, 4, 1), date(end_year, 3, 31)


def get_fy_options(min_year: int | None = None, max_year: int | None = None) -> dict[str, tuple[date, date]]:
    """Build dropdown dict of Indian Financial Years."""
    today = date.today()
    cur_start = today.year if today.month >= 4 else today.year - 1
    lo = min_year if min_year is not None else cur_start - 2
    hi = max_year if max_year is not None else cur_start
    options: dict[str, tuple[date, date]] = {}
    for y in range(hi, lo - 1, -1):
        label = f"FY {y}-{str(y + 1)[-2:]}"
        options[label] = (date(y, 4, 1), date(y + 1, 3, 31))
    return options


def hash_pin(pin: str) -> str:
    """Hash a 4-digit PIN with a fixed application salt."""
    return hashlib.sha256(f"vyapardesk_salt_v1:{pin.strip()}".encode("utf-8")).hexdigest()


def clean_indian_phone(phone: str | None) -> str:
    """Normalize phone number to WhatsApp international format (91XXXXXXXXXX)."""
    if not phone:
        return ""
    digits = re.sub(r"\D", "", str(phone))
    if len(digits) == 10:
        return "91" + digits
    if len(digits) == 11 and digits.startswith("0"):
        return "91" + digits[1:]
    if len(digits) >= 12:
        return digits
    return ""


def build_whatsapp_bill_url(
    sale: dict[str, Any],
    items: list[dict[str, Any]],
    settings: dict[str, Any],
) -> str:
    """Create a 1-tap WhatsApp bill share URL (works on mobile & desktop WhatsApp)."""
    shop_name = settings.get("shop_name") or "Our Shop"
    upi_id = (settings.get("upi_id") or "").strip()
    lines = [
        f"*{shop_name}*",
        f"Bill No: {sale.get('invoice_no', '')} | Date: {fmt_date(sale.get('sale_date'))}",
        f"Customer: {sale.get('customer_name') or 'Walk-in Customer'}",
        "------------------------",
    ]
    for it in items:
        qty_str = f"{float(it['quantity']):g}"
        lines.append(
            f"{it['product_name']} ({qty_str} {it.get('unit', 'pcs')}) = {format_inr(it['line_total'], 2)}"
        )
    lines.append("------------------------")
    if float(sale.get("discount_amount", 0) or 0) > 0:
        lines.append(f"Discount: -{format_inr(sale['discount_amount'], 2)}")
    gst_total = float(sale.get("cgst_amount", 0) or 0) + float(sale.get("sgst_amount", 0) or 0) + float(sale.get("igst_amount", 0) or 0)
    if gst_total > 0:
        lines.append(f"GST Included: {format_inr(gst_total, 2)}")
    lines.append(f"*Total Bill: {format_inr(sale['total_amount'], 2)}*")
    lines.append(f"Paid ({sale.get('payment_mode', 'Cash')}): {format_inr(sale.get('paid_amount', 0), 2)}")
    due = float(sale.get("due_amount", 0) or 0)
    if due > 0.01:
        lines.append(f"*Balance Due (Udhar): {format_inr(due, 2)}*")
        if upi_id:
            lines.append(f"UPI ID for payment: {upi_id}")
    lines.append("Thank you for shopping with us! 🙏")

    msg = quote("\n".join(lines))
    phone = clean_indian_phone(sale.get("customer_phone"))
    if phone:
        return f"https://wa.me/{phone}?text={msg}"
    return f"https://wa.me/?text={msg}"


def build_whatsapp_reminder_url(
    party_name: str,
    phone: str | None,
    balance_due: float,
    settings: dict[str, Any],
) -> str:
    """Create a polite 1-tap WhatsApp payment reminder URL for pending Udhar."""
    shop_name = settings.get("shop_name") or "Our Shop"
    upi_id = (settings.get("upi_id") or "").strip()
    lines = [
        f"Namaste {party_name} ji,",
        f"This is a gentle reminder from *{shop_name}*.",
        f"Your pending balance (Udhar) is *{format_inr(balance_due, 2)}*.",
    ]
    if upi_id:
        lines.append(f"You can pay easily via UPI (GPay / PhonePe / Paytm): *{upi_id}*")
    lines.append("Thank you! 🙏")
    msg = quote("\n".join(lines))
    norm = clean_indian_phone(phone)
    if norm:
        return f"https://wa.me/{norm}?text={msg}"
    return f"https://wa.me/?text={msg}"


def build_upi_link(upi_id: str, shop_name: str, amount: float, note: str = "") -> str:
    """Create a standard UPI deep link (opens GPay / PhonePe / Paytm on mobile)."""
    if not upi_id or amount <= 0:
        return ""
    return (
        f"upi://pay?pa={quote(upi_id.strip())}"
        f"&pn={quote(shop_name.strip() or 'Shop')}"
        f"&am={amount:.2f}&cu=INR&tn={quote(note)}"
    )


def generate_receipt_html(
    sale: dict[str, Any],
    items: list[dict[str, Any]],
    settings: dict[str, Any],
) -> str:
    """Generate a clean, mobile-friendly, printable GST/non-GST HTML invoice."""
    esc = html.escape
    shop_name = esc(settings.get("shop_name") or "My Shop")
    shop_addr = esc(settings.get("shop_address") or "")
    shop_phone = esc(settings.get("shop_phone") or "")
    gstin = esc(settings.get("gstin") or "")
    upi_id = esc(settings.get("upi_id") or "")
    is_gst = bool(sale.get("gst_enabled"))
    title = "TAX INVOICE (GST)" if is_gst else "BILL / RECEIPT"
    is_cancelled = sale.get("status") == "cancelled"

    rows_html = []
    for idx, it in enumerate(items, start=1):
        qty_str = f"{float(it['quantity']):g}"
        hsn_td = f"<td>{esc(str(it.get('hsn_code') or '-'))}</td>" if is_gst else ""
        gst_td = f"<td style='text-align:right'>{float(it.get('gst_rate') or 0):g}%</td>" if is_gst else ""
        disc_val = float(it.get("discount_pct") or 0)
        disc_str = f"{disc_val:g}%" if disc_val > 0 else "-"
        rows_html.append(
            f"<tr>"
            f"<td>{idx}</td>"
            f"<td><strong>{esc(str(it['product_name']))}</strong></td>"
            f"{hsn_td}"
            f"<td style='text-align:right'>{qty_str} {esc(str(it.get('unit') or 'pcs'))}</td>"
            f"<td style='text-align:right'>{format_inr(it['unit_price'], 2)}</td>"
            f"<td style='text-align:right'>{disc_str}</td>"
            f"{gst_td}"
            f"<td style='text-align:right'><strong>{format_inr(it['line_total'], 2)}</strong></td>"
            f"</tr>"
        )

    cgst = float(sale.get("cgst_amount") or 0)
    sgst = float(sale.get("sgst_amount") or 0)
    igst = float(sale.get("igst_amount") or 0)
    tax_rows = ""
    if is_gst:
        if igst > 0:
            tax_rows = f"<tr><td>IGST</td><td style='text-align:right'>{format_inr(igst, 2)}</td></tr>"
        else:
            tax_rows = (
                f"<tr><td>CGST</td><td style='text-align:right'>{format_inr(cgst, 2)}</td></tr>"
                f"<tr><td>SGST</td><td style='text-align:right'>{format_inr(sgst, 2)}</td></tr>"
            )

    disc_row = ""
    if float(sale.get("discount_amount") or 0) > 0:
        disc_row = (
            f"<tr><td>Discount</td>"
            f"<td style='text-align:right'>-{format_inr(sale['discount_amount'], 2)}</td></tr>"
        )

    due = float(sale.get("due_amount") or 0)
    due_color = "#e11d48" if due > 0.01 else "#059669"
    due_bg = "#ffe4e6" if due > 0.01 else "#d1fae5"
    due_label = "Balance Due (Udhar)" if due > 0.01 else "Payment Status"
    due_value = format_inr(due, 2) if due > 0.01 else "PAID"
    watermark = (
        "<div style='color:#e11d48;border:2px solid #e11d48;border-radius:6px;display:inline-block;"
        "padding:4px 12px;font-weight:800;letter-spacing:0.06em;margin-bottom:10px;'>CANCELLED</div>"
        if is_cancelled
        else ""
    )

    hsn_th = "<th>HSN</th>" if is_gst else ""
    gst_th = "<th style='text-align:right'>GST</th>" if is_gst else ""
    gstin_line = f"<div><strong>GSTIN:</strong> {gstin}</div>" if (is_gst and gstin) else ""
    upi_line = f"<div style='margin-top:12px;padding:10px 14px;background:#eef2ff;border:1px solid #c7d2fe;border-radius:8px;font-size:13px;color:#312e81;'><strong>Pay via UPI (GPay / PhonePe / Paytm):</strong> {upi_id}</div>" if upi_id else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(str(sale.get('invoice_no', 'Invoice')))}</title>
<style>
  body {{ font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; background:#f4f6fb; color:#0f172a; margin:0; padding:18px; font-variant-numeric: tabular-nums; }}
  .invoice {{ max-width:740px; margin:0 auto; background:#fff; border:1px solid #e2e8f0; border-radius:16px; padding:26px; box-shadow:0 8px 28px rgba(15,23,42,0.07); }}
  .header {{ display:flex; justify-content:space-between; flex-wrap:wrap; gap:12px; border-bottom:3px solid #4f46e5; padding-bottom:16px; margin-bottom:18px; }}
  .shop-name {{ font-size:23px; font-weight:800; color:#1e1b4b; margin:0 0 4px; letter-spacing:-0.02em; }}
  .badge {{ background:#eef2ff; color:#3730a3; border:1px solid #c7d2fe; font-weight:700; font-size:11.5px; padding:4px 12px; border-radius:99px; display:inline-block; letter-spacing:0.04em; }}
  .meta {{ display:flex; justify-content:space-between; flex-wrap:wrap; gap:12px; background:#f8fafc; border:1px solid #e2e8f0; padding:14px 16px; border-radius:10px; font-size:13px; margin-bottom:18px; }}
  .status-pill {{ display:inline-block; margin-top:4px; background:{due_bg}; color:{due_color}; padding:2px 10px; border-radius:99px; font-size:11.5px; font-weight:800; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th {{ background:#eef2ff; color:#312e81; text-align:left; padding:10px 8px; border-bottom:2px solid #c7d2fe; font-size:12px; text-transform:uppercase; letter-spacing:0.04em; }}
  td {{ padding:10px 8px; border-bottom:1px solid #e2e8f0; vertical-align:top; }}
  tbody tr:hover {{ background:#f8fafc; }}
  .totals {{ width:100%; max-width:320px; margin-left:auto; margin-top:16px; }}
  .totals td {{ border:none; padding:5px 8px; font-size:14px; }}
  .grand td {{ border-top:2px solid #312e81; color:#1e1b4b; font-size:17.5px; font-weight:800; padding-top:10px; }}
  .footer {{ margin-top:24px; padding-top:12px; border-top:1px dashed #cbd5e1; font-size:12px; color:#64748b; display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }}
  .print-btn {{ background:linear-gradient(135deg,#6366f1 0%,#4f46e5 55%,#3730a3 100%); color:#ffffff; border:none; padding:10px 20px; border-radius:10px; font-weight:700; cursor:pointer; margin-bottom:12px; box-shadow:0 4px 12px rgba(79,70,229,0.28); }}
  @media print {{ body {{ background:#fff; padding:0; }} .invoice {{ border:none; box-shadow:none; }} .print-btn {{ display:none; }} }}
</style>
</head>
<body>
<div style="max-width:740px;margin:0 auto;text-align:right;">
  <button class="print-btn" onclick="window.print()">Print / Save as PDF</button>
</div>
<div class="invoice">
  {watermark}
  <div class="header">
    <div>
      <div class="shop-name">{shop_name}</div>
      <div style="font-size:13px;color:#475569;">{shop_addr}</div>
      <div style="font-size:13px;color:#475569;">Phone: {shop_phone}</div>
      {gstin_line}
    </div>
    <div style="text-align:right;">
      <span class="badge">{title}</span>
      <div style="margin-top:8px;font-size:14px;"><strong>Invoice No:</strong> {esc(str(sale.get('invoice_no', '')))}</div>
      <div style="font-size:13px;color:#475569;"><strong>Date:</strong> {fmt_date(sale.get('sale_date'))}</div>
    </div>
  </div>
  <div class="meta">
    <div>
      <div style="color:#64748b;font-size:11px;text-transform:uppercase;font-weight:700;">Bill To</div>
      <div style="font-weight:700;font-size:14px;">{esc(str(sale.get('customer_name') or 'Walk-in Customer'))}</div>
      <div>{esc(str(sale.get('customer_phone') or ''))}</div>
    </div>
    <div style="text-align:right;">
      <div style="color:#64748b;font-size:11px;text-transform:uppercase;font-weight:700;">Payment</div>
      <div style="font-weight:700;">{esc(str(sale.get('payment_mode', 'Cash')))}</div>
      <div class="status-pill">{due_label}: {due_value}</div>
    </div>
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Item</th>
        {hsn_th}
        <th style="text-align:right">Qty</th>
        <th style="text-align:right">Rate</th>
        <th style="text-align:right">Disc</th>
        {gst_th}
        <th style="text-align:right">Amount</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows_html)}
    </tbody>
  </table>
  <table class="totals">
    <tr><td>Subtotal</td><td style="text-align:right">{format_inr(sale.get('subtotal', 0), 2)}</td></tr>
    {disc_row}
    {tax_rows}
    <tr class="grand"><td>Grand Total</td><td style="text-align:right">{format_inr(sale.get('total_amount', 0), 2)}</td></tr>
    <tr><td>Paid Amount</td><td style="text-align:right">{format_inr(sale.get('paid_amount', 0), 2)}</td></tr>
    <tr><td style="color:{due_color};font-weight:700;">{due_label}</td><td style="text-align:right;color:{due_color};font-weight:700;">{due_value}</td></tr>
  </table>
  {upi_line}
  <div class="footer">
    <div>Thank you for your business! Visit again.</div>
    <div>Authorized Signatory</div>
  </div>
</div>
</body>
</html>"""


def calculate_line_amounts(
    quantity: float,
    unit_price: float,
    discount_pct: float = 0.0,
    gst_rate: float = 0.0,
    gst_enabled: bool = False,
) -> dict[str, float]:
    """Compute line taxable amount, GST, and total (tax added on top of taxable value)."""
    gross = max(0.0, float(quantity)) * max(0.0, float(unit_price))
    discount_amt = gross * (max(0.0, min(100.0, float(discount_pct))) / 100.0)
    taxable = gross - discount_amt
    gst_amt = taxable * (float(gst_rate) / 100.0) if gst_enabled else 0.0
    total = taxable + gst_amt
    return {
        "gross": round(gross, 2),
        "discount_amount": round(discount_amt, 2),
        "taxable_amount": round(taxable, 2),
        "gst_amount": round(gst_amt, 2),
        "line_total": round(total, 2),
    }
