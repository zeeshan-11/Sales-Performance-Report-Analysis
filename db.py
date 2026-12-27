"""SQLite persistence layer with atomic stock transactions, party khata, seed data, and backup/restore."""

from __future__ import annotations

import json
import os
import random
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from utils import calculate_line_amounts, hash_pin

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
DEFAULT_DB_PATH = DATA_DIR / "vyapardesk.db"

DEFAULT_SETTINGS: dict[str, str] = {
    "shop_name": "Apna business",
    "owner_name": "Rajesh Sharma",
    "shop_phone": "9829012345",
    "shop_address": "Main Bazaar Road, Vaishali Nagar, Jaipur, Rajasthan",
    "upi_id": "sharmastore@upi",
    "gst_enabled": "1",
    "gstin": "08ABCPS1234K1Z5",
    "state_name": "Rajasthan",
    "language": "en",
    "theme_mode": "light",
    "pin_enabled": "0",
    "pin_hash": "",
    "invoice_prefix": "INV",
    "invoice_seq": "1",
    "purchase_prefix": "PUR",
    "purchase_seq": "1",
    "opening_cash": "5000",
    "allow_negative_stock": "0",
    "is_demo_data": "0",
}


def get_db_path(custom_path: str | Path | None = None) -> Path:
    if custom_path:
        p = Path(custom_path)
    elif os.environ.get("VYAPARDESK_DB_PATH"):
        p = Path(os.environ["VYAPARDESK_DB_PATH"])
    else:
        p = DEFAULT_DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


@contextmanager
def connect(db_path: str | Path | None = None):
    path = get_db_path(db_path)
    conn = sqlite3.connect(str(path), timeout=20.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None, seed_if_empty: bool = True) -> None:
    """Create all tables and optionally load realistic Indian SMB sample data on first run."""
    with connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                sku TEXT,
                category TEXT DEFAULT 'General',
                unit TEXT DEFAULT 'pcs',
                cost_price REAL NOT NULL DEFAULT 0,
                selling_price REAL NOT NULL DEFAULT 0,
                stock_qty REAL NOT NULL DEFAULT 0,
                low_stock_limit REAL NOT NULL DEFAULT 5,
                gst_rate REAL NOT NULL DEFAULT 0,
                hsn_code TEXT DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS parties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                address TEXT DEFAULT '',
                gstin TEXT DEFAULT '',
                state_name TEXT DEFAULT '',
                party_type TEXT NOT NULL CHECK (party_type IN ('customer', 'supplier')),
                opening_balance REAL NOT NULL DEFAULT 0,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_no TEXT NOT NULL UNIQUE,
                sale_date TEXT NOT NULL,
                customer_id INTEGER,
                customer_name TEXT NOT NULL,
                customer_phone TEXT DEFAULT '',
                supply_type TEXT DEFAULT 'intra',
                subtotal REAL NOT NULL DEFAULT 0,
                discount_amount REAL NOT NULL DEFAULT 0,
                gst_enabled INTEGER NOT NULL DEFAULT 0,
                cgst_amount REAL NOT NULL DEFAULT 0,
                sgst_amount REAL NOT NULL DEFAULT 0,
                igst_amount REAL NOT NULL DEFAULT 0,
                total_amount REAL NOT NULL DEFAULT 0,
                total_cost REAL NOT NULL DEFAULT 0,
                gross_profit REAL NOT NULL DEFAULT 0,
                payment_mode TEXT NOT NULL DEFAULT 'Cash',
                cash_paid REAL NOT NULL DEFAULT 0,
                upi_paid REAL NOT NULL DEFAULT 0,
                card_paid REAL NOT NULL DEFAULT 0,
                bank_paid REAL NOT NULL DEFAULT 0,
                paid_amount REAL NOT NULL DEFAULT 0,
                due_amount REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'cancelled')),
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES parties(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS sale_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_id INTEGER NOT NULL,
                product_id INTEGER,
                product_name TEXT NOT NULL,
                unit TEXT DEFAULT 'pcs',
                hsn_code TEXT DEFAULT '',
                quantity REAL NOT NULL,
                unit_price REAL NOT NULL,
                unit_cost REAL NOT NULL DEFAULT 0,
                discount_pct REAL NOT NULL DEFAULT 0,
                gst_rate REAL NOT NULL DEFAULT 0,
                taxable_amount REAL NOT NULL DEFAULT 0,
                gst_amount REAL NOT NULL DEFAULT 0,
                line_total REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bill_no TEXT NOT NULL UNIQUE,
                supplier_bill_no TEXT DEFAULT '',
                purchase_date TEXT NOT NULL,
                supplier_id INTEGER,
                supplier_name TEXT NOT NULL,
                subtotal REAL NOT NULL DEFAULT 0,
                gst_amount REAL NOT NULL DEFAULT 0,
                total_amount REAL NOT NULL DEFAULT 0,
                payment_mode TEXT NOT NULL DEFAULT 'Cash',
                paid_amount REAL NOT NULL DEFAULT 0,
                due_amount REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'cancelled')),
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (supplier_id) REFERENCES parties(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS purchase_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                purchase_id INTEGER NOT NULL,
                product_id INTEGER,
                product_name TEXT NOT NULL,
                unit TEXT DEFAULT 'pcs',
                quantity REAL NOT NULL,
                unit_cost REAL NOT NULL,
                gst_rate REAL NOT NULL DEFAULT 0,
                line_total REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (purchase_id) REFERENCES purchases(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS stock_movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER,
                product_name TEXT NOT NULL,
                movement_date TEXT NOT NULL,
                movement_type TEXT NOT NULL,
                quantity_change REAL NOT NULL,
                balance_after REAL NOT NULL,
                ref_no TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                party_id INTEGER NOT NULL,
                party_type TEXT NOT NULL CHECK (party_type IN ('customer', 'supplier')),
                payment_date TEXT NOT NULL,
                amount REAL NOT NULL,
                payment_mode TEXT NOT NULL DEFAULT 'Cash',
                direction TEXT NOT NULL CHECK (direction IN ('IN', 'OUT')),
                ref_note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (party_id) REFERENCES parties(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expense_date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                payment_mode TEXT NOT NULL DEFAULT 'Cash',
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
            CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales(customer_id);
            CREATE INDEX IF NOT EXISTS idx_purchases_date ON purchases(purchase_date);
            CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(expense_date);
            CREATE INDEX IF NOT EXISTS idx_movements_prod ON stock_movements(product_id);
            """
        )

        # Ensure default settings exist
        for k, v in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v)
            )

        prod_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        sales_count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]

    if seed_if_empty and prod_count == 0 and sales_count == 0:
        seed_demo_data(db_path)


# ── SETTINGS ──────────────────────────────────────────────────────────────────

def get_settings(db_path: str | Path | None = None) -> dict[str, str]:
    with connect(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    data = dict(DEFAULT_SETTINGS)
    for r in rows:
        data[r["key"]] = r["value"]
    return data


def update_settings(updates: dict[str, Any], db_path: str | Path | None = None) -> None:
    with connect(db_path) as conn:
        for k, v in updates.items():
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (k, str(v)),
            )


def _next_number(conn: sqlite3.Connection, prefix_key: str, seq_key: str) -> str:
    prefix_row = conn.execute("SELECT value FROM settings WHERE key = ?", (prefix_key,)).fetchone()
    seq_row = conn.execute("SELECT value FROM settings WHERE key = ?", (seq_key,)).fetchone()
    prefix = prefix_row["value"] if prefix_row else "DOC"
    seq = int(seq_row["value"]) if seq_row else 1
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (seq_key, str(seq + 1)),
    )
    year_tag = date.today().strftime("%y%m")
    return f"{prefix}-{year_tag}-{seq:04d}"


# ── PRODUCTS / STOCK ──────────────────────────────────────────────────────────

def list_products(include_inactive: bool = False, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM products"
    if not include_inactive:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY name COLLATE NOCASE"
    with connect(db_path) as conn:
        df = pd.read_sql_query(sql, conn)
    return df


def add_product(
    name: str,
    category: str = "General",
    unit: str = "pcs",
    cost_price: float = 0.0,
    selling_price: float = 0.0,
    stock_qty: float = 0.0,
    low_stock_limit: float = 5.0,
    gst_rate: float = 0.0,
    hsn_code: str = "",
    sku: str = "",
    db_path: str | Path | None = None,
) -> int:
    now = datetime.now().isoformat(timespec="seconds")
    today_s = date.today().isoformat()
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO products
                (name, sku, category, unit, cost_price, selling_price, stock_qty,
                 low_stock_limit, gst_rate, hsn_code, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                name.strip(), sku.strip(), category, unit,
                round(float(cost_price), 2), round(float(selling_price), 2),
                round(float(stock_qty), 3), round(float(low_stock_limit), 3),
                float(gst_rate), hsn_code.strip(), now, now,
            ),
        )
        pid = int(cur.lastrowid)
        if float(stock_qty) != 0:
            conn.execute(
                """
                INSERT INTO stock_movements
                    (product_id, product_name, movement_date, movement_type,
                     quantity_change, balance_after, ref_no, notes, created_at)
                VALUES (?, ?, ?, 'OPENING', ?, ?, 'OPEN', 'Opening stock', ?)
                """,
                (pid, name.strip(), today_s, round(float(stock_qty), 3), round(float(stock_qty), 3), now),
            )
    return pid


def update_product(product_id: int, updates: dict[str, Any], db_path: str | Path | None = None) -> None:
    allowed = {
        "name", "sku", "category", "unit", "cost_price", "selling_price",
        "low_stock_limit", "gst_rate", "hsn_code", "is_active",
    }
    fields = []
    params = []
    for k, v in updates.items():
        if k in allowed:
            fields.append(f"{k} = ?")
            params.append(v)
    if not fields:
        return
    fields.append("updated_at = ?")
    params.append(datetime.now().isoformat(timespec="seconds"))
    params.append(product_id)
    with connect(db_path) as conn:
        conn.execute(f"UPDATE products SET {', '.join(fields)} WHERE id = ?", params)


def adjust_stock(
    product_id: int,
    qty_change: float,
    movement_type: str,
    notes: str = "",
    movement_date: str | None = None,
    db_path: str | Path | None = None,
) -> float:
    """Safely adjust product stock (+ for stock in, - for damaged/expired/out) with audit log."""
    now = datetime.now().isoformat(timespec="seconds")
    mdate = movement_date or date.today().isoformat()
    with connect(db_path) as conn:
        row = conn.execute("SELECT name, stock_qty FROM products WHERE id = ?", (product_id,)).fetchone()
        if not row:
            raise ValueError("Product not found.")
        new_qty = round(float(row["stock_qty"]) + float(qty_change), 3)
        conn.execute(
            "UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?",
            (new_qty, now, product_id),
        )
        conn.execute(
            """
            INSERT INTO stock_movements
                (product_id, product_name, movement_date, movement_type,
                 quantity_change, balance_after, ref_no, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'ADJ', ?, ?)
            """,
            (product_id, row["name"], mdate, movement_type, round(float(qty_change), 3), new_qty, notes.strip(), now),
        )
    return new_qty


def get_stock_movements(limit: int = 200, product_id: int | None = None, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM stock_movements"
    params: list[Any] = []
    if product_id is not None:
        sql += " WHERE product_id = ?"
        params.append(product_id)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def _safe_float(val: Any, default: float = 0.0) -> float:
    """Safely parse numeric strings (handles ₹, commas, blanks, and NaN)."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    s = str(val).replace("₹", "").replace(",", "").strip()
    if not s or s.lower() in ("nan", "none", "-"):
        return default
    try:
        return float(s)
    except ValueError:
        return default


def bulk_import_products(df: pd.DataFrame, db_path: str | Path | None = None) -> tuple[int, int]:
    """Import/upsert products from a CSV/Excel DataFrame. Returns (added, updated)."""
    added, updated = 0, 0
    now = datetime.now().isoformat(timespec="seconds")
    today_s = date.today().isoformat()

    col_map = {str(c).strip().lower(): c for c in df.columns}

    def pick(row, *names, default=""):
        for n in names:
            if n in col_map and pd.notna(row[col_map[n]]):
                return row[col_map[n]]
        return default

    with connect(db_path) as conn:
        for _, row in df.iterrows():
            name = str(pick(row, "name", "item", "item name", "product", "product name")).strip()
            if not name:
                continue
            category = str(pick(row, "category", default="General")).strip() or "General"
            unit = str(pick(row, "unit", default="pcs")).strip() or "pcs"
            cost = _safe_float(pick(row, "cost_price", "cost", "purchase price", default=0), 0.0)
            sell = _safe_float(pick(row, "selling_price", "price", "mrp", "rate", default=0), 0.0)
            qty = _safe_float(pick(row, "stock_qty", "stock", "qty", "quantity", default=0), 0.0)
            low = _safe_float(pick(row, "low_stock_limit", "low stock", "reorder level", default=5), 5.0)
            gst = _safe_float(pick(row, "gst_rate", "gst", "gst %", default=0), 0.0)
            hsn = str(pick(row, "hsn_code", "hsn", default="")).strip()
            sku = str(pick(row, "sku", "barcode", default="")).strip()

            existing = conn.execute(
                "SELECT id, stock_qty FROM products WHERE LOWER(name) = LOWER(?) AND is_active = 1",
                (name,),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE products
                    SET category=?, unit=?, cost_price=?, selling_price=?, stock_qty=?,
                        low_stock_limit=?, gst_rate=?, hsn_code=?, sku=?, updated_at=?
                    WHERE id=?
                    """,
                    (category, unit, cost, sell, qty, low, gst, hsn, sku, now, existing["id"]),
                )
                delta = round(qty - float(existing["stock_qty"]), 3)
                if delta != 0:
                    conn.execute(
                        """
                        INSERT INTO stock_movements
                            (product_id, product_name, movement_date, movement_type,
                             quantity_change, balance_after, ref_no, notes, created_at)
                        VALUES (?, ?, ?, 'ADJUST_IN', ?, ?, 'IMPORT', 'Bulk import update', ?)
                        """,
                        (existing["id"], name, today_s, delta, qty, now),
                    )
                updated += 1
            else:
                cur = conn.execute(
                    """
                    INSERT INTO products
                        (name, sku, category, unit, cost_price, selling_price, stock_qty,
                         low_stock_limit, gst_rate, hsn_code, is_active, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (name, sku, category, unit, cost, sell, qty, low, gst, hsn, now, now),
                )
                if qty != 0:
                    conn.execute(
                        """
                        INSERT INTO stock_movements
                            (product_id, product_name, movement_date, movement_type,
                             quantity_change, balance_after, ref_no, notes, created_at)
                        VALUES (?, ?, ?, 'OPENING', ?, ?, 'IMPORT', 'Bulk import', ?)
                        """,
                        (int(cur.lastrowid), name, today_s, qty, qty, now),
                    )
                added += 1
    return added, updated


# ── PARTIES (CUSTOMERS & SUPPLIERS) ───────────────────────────────────────────

def list_parties(party_type: str | None = None, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM parties"
    params: list[Any] = []
    if party_type in ("customer", "supplier"):
        sql += " WHERE party_type = ?"
        params.append(party_type)
    sql += " ORDER BY name COLLATE NOCASE"
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def add_party(
    name: str,
    party_type: str,
    phone: str = "",
    address: str = "",
    gstin: str = "",
    state_name: str = "",
    opening_balance: float = 0.0,
    notes: str = "",
    db_path: str | Path | None = None,
) -> int:
    now = datetime.now().isoformat(timespec="seconds")
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO parties
                (name, phone, address, gstin, state_name, party_type, opening_balance, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name.strip(), phone.strip(), address.strip(), gstin.strip(),
                state_name.strip(), party_type, round(float(opening_balance), 2), notes.strip(), now,
            ),
        )
        return int(cur.lastrowid)


def get_party_balances(party_type: str, db_path: str | Path | None = None) -> pd.DataFrame:
    """Compute exact live Udhar balance for every customer or supplier."""
    with connect(db_path) as conn:
        if party_type == "customer":
            sql = """
            SELECT
                p.id, p.name, p.phone, p.address, p.gstin, p.state_name, p.opening_balance,
                COALESCE(s.total_sales, 0) AS total_business,
                COALESCE(s.credit_due, 0) AS credit_from_bills,
                COALESCE(pay.total_paid, 0) AS payments_settled,
                ROUND(p.opening_balance + COALESCE(s.credit_due, 0) - COALESCE(pay.total_paid, 0), 2) AS balance_due
            FROM parties p
            LEFT JOIN (
                SELECT customer_id, SUM(total_amount) AS total_sales, SUM(due_amount) AS credit_due
                FROM sales WHERE status = 'active' AND customer_id IS NOT NULL
                GROUP BY customer_id
            ) s ON s.customer_id = p.id
            LEFT JOIN (
                SELECT party_id, SUM(amount) AS total_paid
                FROM payments WHERE party_type = 'customer' AND direction = 'IN'
                GROUP BY party_id
            ) pay ON pay.party_id = p.id
            WHERE p.party_type = 'customer'
            ORDER BY balance_due DESC, p.name COLLATE NOCASE
            """
        else:
            sql = """
            SELECT
                p.id, p.name, p.phone, p.address, p.gstin, p.state_name, p.opening_balance,
                COALESCE(pu.total_purch, 0) AS total_business,
                COALESCE(pu.credit_due, 0) AS credit_from_bills,
                COALESCE(pay.total_paid, 0) AS payments_settled,
                ROUND(p.opening_balance + COALESCE(pu.credit_due, 0) - COALESCE(pay.total_paid, 0), 2) AS balance_due
            FROM parties p
            LEFT JOIN (
                SELECT supplier_id, SUM(total_amount) AS total_purch, SUM(due_amount) AS credit_due
                FROM purchases WHERE status = 'active' AND supplier_id IS NOT NULL
                GROUP BY supplier_id
            ) pu ON pu.supplier_id = p.id
            LEFT JOIN (
                SELECT party_id, SUM(amount) AS total_paid
                FROM payments WHERE party_type = 'supplier' AND direction = 'OUT'
                GROUP BY party_id
            ) pay ON pay.party_id = p.id
            WHERE p.party_type = 'supplier'
            ORDER BY balance_due DESC, p.name COLLATE NOCASE
            """
        return pd.read_sql_query(sql, conn)


def record_payment(
    party_id: int,
    party_type: str,
    amount: float,
    payment_mode: str = "Cash",
    payment_date: str | None = None,
    ref_note: str = "",
    db_path: str | Path | None = None,
) -> int:
    if float(amount) <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    direction = "IN" if party_type == "customer" else "OUT"
    pdate = payment_date or date.today().isoformat()
    now = datetime.now().isoformat(timespec="seconds")
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO payments (party_id, party_type, payment_date, amount, payment_mode, direction, ref_note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (party_id, party_type, pdate, round(float(amount), 2), payment_mode, direction, ref_note.strip(), now),
        )
        return int(cur.lastrowid)


def get_party_ledger(party_id: int, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Return chronological ledger entries for a single customer or supplier."""
    entries: list[dict[str, Any]] = []
    with connect(db_path) as conn:
        p = conn.execute("SELECT * FROM parties WHERE id = ?", (party_id,)).fetchone()
        if not p:
            return []
        if float(p["opening_balance"] or 0) != 0:
            entries.append({
                "date": "Opening",
                "sort_key": "0000-00-00",
                "type": "Opening Balance",
                "ref": "OPEN",
                "debit": float(p["opening_balance"]),
                "credit": 0.0,
                "mode": "-",
                "note": "Opening balance",
            })
        if p["party_type"] == "customer":
            for s in conn.execute(
                "SELECT * FROM sales WHERE customer_id = ? AND status = 'active' ORDER BY sale_date, id",
                (party_id,),
            ).fetchall():
                entries.append({
                    "date": s["sale_date"],
                    "sort_key": s["sale_date"],
                    "type": "Sale Bill",
                    "ref": s["invoice_no"],
                    "debit": float(s["total_amount"]),
                    "credit": float(s["paid_amount"]),
                    "mode": s["payment_mode"],
                    "note": s["notes"],
                })
        else:
            for pu in conn.execute(
                "SELECT * FROM purchases WHERE supplier_id = ? AND status = 'active' ORDER BY purchase_date, id",
                (party_id,),
            ).fetchall():
                entries.append({
                    "date": pu["purchase_date"],
                    "sort_key": pu["purchase_date"],
                    "type": "Purchase Bill",
                    "ref": pu["bill_no"],
                    "debit": float(pu["total_amount"]),
                    "credit": float(pu["paid_amount"]),
                    "mode": pu["payment_mode"],
                    "note": pu["notes"],
                })
        for pay in conn.execute(
            "SELECT * FROM payments WHERE party_id = ? ORDER BY payment_date, id",
            (party_id,),
        ).fetchall():
            entries.append({
                "date": pay["payment_date"],
                "sort_key": pay["payment_date"],
                "type": "Payment Jama",
                "ref": f"PAY-{pay['id']}",
                "debit": 0.0,
                "credit": float(pay["amount"]),
                "mode": pay["payment_mode"],
                "note": pay["ref_note"],
            })

    entries.sort(key=lambda e: (e.pop("sort_key"), e["ref"]))
    running = 0.0
    for e in entries:
        running = round(running + e["debit"] - e["credit"], 2)
        e["balance"] = running
    return entries


# ── SALES (AUTO-DEDUCT STOCK) ─────────────────────────────────────────────────

def create_sale(
    items: list[dict[str, Any]],
    sale_date: str | None = None,
    customer_id: int | None = None,
    customer_name: str = "Walk-in Customer",
    customer_phone: str = "",
    payment_mode: str = "Cash",
    paid_amount: float | None = None,
    cash_paid: float = 0.0,
    upi_paid: float = 0.0,
    card_paid: float = 0.0,
    bank_paid: float = 0.0,
    advance_mode: str = "Cash",
    gst_enabled: bool = False,
    supply_type: str = "intra",
    notes: str = "",
    allow_negative_stock: bool = False,
    db_path: str | Path | None = None,
) -> tuple[int, str]:
    """Atomically create a sales bill, deduct stock, and record stock movements."""
    if not items:
        raise ValueError("Please add at least one item to the bill.")

    sdate = sale_date or date.today().isoformat()
    now = datetime.now().isoformat(timespec="seconds")

    with connect(db_path) as conn:
        subtotal = 0.0
        discount_total = 0.0
        gst_total = 0.0
        total_amount = 0.0
        total_cost = 0.0
        prepared_items: list[dict[str, Any]] = []
        requested_by_product: dict[int, float] = {}

        for item in items:
            pid = int(item["product_id"])
            qty = float(item["quantity"])
            if qty <= 0:
                raise ValueError("Item quantity must be greater than zero.")
            prod = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if not prod:
                raise ValueError(f"Product ID {pid} not found.")
            requested_by_product[pid] = requested_by_product.get(pid, 0.0) + qty
            if not allow_negative_stock and requested_by_product[pid] > float(prod["stock_qty"]):
                raise ValueError(
                    f"Not enough stock for '{prod['name']}'. Available: {float(prod['stock_qty']):g} {prod['unit']}, "
                    f"Requested total: {requested_by_product[pid]:g} {prod['unit']}."
                )

            unit_price = float(item.get("unit_price", prod["selling_price"]))
            unit_cost = float(prod["cost_price"])
            disc_pct = float(item.get("discount_pct", 0.0))
            gst_rate = float(item.get("gst_rate", prod["gst_rate"]))
            calc = calculate_line_amounts(qty, unit_price, disc_pct, gst_rate, gst_enabled)

            subtotal += calc["gross"]
            discount_total += calc["discount_amount"]
            gst_total += calc["gst_amount"]
            total_amount += calc["line_total"]
            total_cost += qty * unit_cost

            prepared_items.append({
                "product_id": pid,
                "product_name": prod["name"],
                "unit": prod["unit"],
                "hsn_code": prod["hsn_code"] or "",
                "quantity": round(qty, 3),
                "unit_price": round(unit_price, 2),
                "unit_cost": round(unit_cost, 2),
                "discount_pct": round(disc_pct, 2),
                "gst_rate": gst_rate if gst_enabled else 0.0,
                "taxable_amount": calc["taxable_amount"],
                "gst_amount": calc["gst_amount"],
                "line_total": calc["line_total"],
                "current_stock": float(prod["stock_qty"]),
            })

        total_amount = round(total_amount, 2)
        taxable_total = round(subtotal - discount_total, 2)
        total_cost = round(total_cost, 2)
        # Gross profit is net sales (ex-GST) minus cost of goods sold
        gross_profit = round(taxable_total - total_cost, 2)

        if gst_enabled:
            if supply_type == "inter":
                cgst_amt, sgst_amt, igst_amt = 0.0, 0.0, round(gst_total, 2)
            else:
                cgst_amt = round(gst_total / 2.0, 2)
                sgst_amt = round(gst_total - cgst_amt, 2)
                igst_amt = 0.0
        else:
            cgst_amt, sgst_amt, igst_amt = 0.0, 0.0, 0.0

        # Resolve payment breakdown
        if payment_mode == "Split":
            c_p, u_p, cr_p, b_p = map(lambda x: round(max(0.0, float(x)), 2), (cash_paid, upi_paid, card_paid, bank_paid))
            split_sum = round(c_p + u_p + cr_p + b_p, 2)
            if split_sum > total_amount + 0.01:
                raise ValueError(
                    f"Split payment total (₹{split_sum:,.2f}) cannot exceed bill total (₹{total_amount:,.2f})."
                )
            resolved_paid = min(total_amount, split_sum)
        elif payment_mode == "Udhar":
            resolved_paid = round(max(0.0, float(paid_amount or 0.0)), 2)
            resolved_paid = min(total_amount, resolved_paid)
            c_p = resolved_paid if advance_mode == "Cash" else 0.0
            u_p = resolved_paid if advance_mode == "UPI" else 0.0
            cr_p = resolved_paid if advance_mode == "Card" else 0.0
            b_p = resolved_paid if advance_mode == "Bank Transfer" else 0.0
        else:
            resolved_paid = total_amount if paid_amount is None else min(total_amount, max(0.0, round(float(paid_amount), 2)))
            c_p = resolved_paid if payment_mode == "Cash" else 0.0
            u_p = resolved_paid if payment_mode == "UPI" else 0.0
            cr_p = resolved_paid if payment_mode == "Card" else 0.0
            b_p = resolved_paid if payment_mode == "Bank Transfer" else 0.0

        due_amount = round(max(0.0, total_amount - resolved_paid), 2)
        if due_amount > 0.01 and not customer_id:
            raise ValueError("Please select a Customer for Udhar / partial-payment bills so we can track the due amount.")

        invoice_no = _next_number(conn, "invoice_prefix", "invoice_seq")
        cur = conn.execute(
            """
            INSERT INTO sales (
                invoice_no, sale_date, customer_id, customer_name, customer_phone, supply_type,
                subtotal, discount_amount, gst_enabled, cgst_amount, sgst_amount, igst_amount,
                total_amount, total_cost, gross_profit, payment_mode,
                cash_paid, upi_paid, card_paid, bank_paid, paid_amount, due_amount,
                status, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (
                invoice_no, sdate, customer_id, customer_name.strip() or "Walk-in Customer",
                customer_phone.strip(), supply_type, round(subtotal, 2), round(discount_total, 2),
                1 if gst_enabled else 0, cgst_amt, sgst_amt, igst_amt,
                total_amount, total_cost, gross_profit, payment_mode,
                c_p, u_p, cr_p, b_p, resolved_paid, due_amount, notes.strip(), now,
            ),
        )
        sale_id = int(cur.lastrowid)

        for pit in prepared_items:
            conn.execute(
                """
                INSERT INTO sale_items (
                    sale_id, product_id, product_name, unit, hsn_code, quantity,
                    unit_price, unit_cost, discount_pct, gst_rate, taxable_amount, gst_amount, line_total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_id, pit["product_id"], pit["product_name"], pit["unit"], pit["hsn_code"],
                    pit["quantity"], pit["unit_price"], pit["unit_cost"], pit["discount_pct"],
                    pit["gst_rate"], pit["taxable_amount"], pit["gst_amount"], pit["line_total"],
                ),
            )
            # Re-read live stock inside transaction to avoid stale reads if same product appears twice
            live_stock = float(
                conn.execute("SELECT stock_qty FROM products WHERE id = ?", (pit["product_id"],)).fetchone()["stock_qty"]
            )
            new_stock = round(live_stock - pit["quantity"], 3)
            conn.execute(
                "UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?",
                (new_stock, now, pit["product_id"]),
            )
            conn.execute(
                """
                INSERT INTO stock_movements (
                    product_id, product_name, movement_date, movement_type,
                    quantity_change, balance_after, ref_no, notes, created_at
                ) VALUES (?, ?, ?, 'SALE', ?, ?, ?, ?, ?)
                """,
                (
                    pit["product_id"], pit["product_name"], sdate, -pit["quantity"],
                    new_stock, invoice_no, f"Sold to {customer_name}", now,
                ),
            )
    return sale_id, invoice_no


def cancel_sale(sale_id: int, db_path: str | Path | None = None) -> None:
    """Cancel a sale bill and restore its deducted stock atomically."""
    now = datetime.now().isoformat(timespec="seconds")
    today_s = date.today().isoformat()
    with connect(db_path) as conn:
        sale = conn.execute("SELECT * FROM sales WHERE id = ?", (sale_id,)).fetchone()
        if not sale:
            raise ValueError("Bill not found.")
        if sale["status"] == "cancelled":
            raise ValueError("Bill is already cancelled.")
        items = conn.execute("SELECT * FROM sale_items WHERE sale_id = ?", (sale_id,)).fetchall()
        conn.execute("UPDATE sales SET status = 'cancelled' WHERE id = ?", (sale_id,))
        for it in items:
            if it["product_id"] is None:
                continue
            prod = conn.execute("SELECT stock_qty FROM products WHERE id = ?", (it["product_id"],)).fetchone()
            if not prod:
                continue
            new_qty = round(float(prod["stock_qty"]) + float(it["quantity"]), 3)
            conn.execute(
                "UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?",
                (new_qty, now, it["product_id"]),
            )
            conn.execute(
                """
                INSERT INTO stock_movements (
                    product_id, product_name, movement_date, movement_type,
                    quantity_change, balance_after, ref_no, notes, created_at
                ) VALUES (?, ?, ?, 'SALE_CANCEL', ?, ?, ?, 'Bill cancelled — stock restored', ?)
                """,
                (it["product_id"], it["product_name"], today_s, float(it["quantity"]), new_qty, sale["invoice_no"], now),
            )


def get_sale_detail(sale_id: int, db_path: str | Path | None = None) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    with connect(db_path) as conn:
        s = conn.execute("SELECT * FROM sales WHERE id = ?", (sale_id,)).fetchone()
        if not s:
            return None, []
        items = conn.execute("SELECT * FROM sale_items WHERE sale_id = ?", (sale_id,)).fetchall()
        return dict(s), [dict(i) for i in items]


# ── PURCHASES / RESTOCK (AUTO-ADD STOCK) ──────────────────────────────────────

def create_purchase(
    items: list[dict[str, Any]],
    purchase_date: str | None = None,
    supplier_id: int | None = None,
    supplier_name: str = "Cash Supplier",
    supplier_bill_no: str = "",
    payment_mode: str = "Cash",
    paid_amount: float | None = None,
    gst_enabled: bool = False,
    update_cost_price: bool = True,
    notes: str = "",
    db_path: str | Path | None = None,
) -> tuple[int, str]:
    """Atomically record a purchase/restock bill, add stock, and update weighted-avg cost."""
    if not items:
        raise ValueError("Please add at least one item to restock.")

    pdate = purchase_date or date.today().isoformat()
    now = datetime.now().isoformat(timespec="seconds")

    with connect(db_path) as conn:
        subtotal = 0.0
        gst_total = 0.0
        prepared: list[dict[str, Any]] = []

        for item in items:
            pid = int(item["product_id"])
            qty = float(item["quantity"])
            unit_cost = float(item["unit_cost"])
            if qty <= 0:
                raise ValueError("Restock quantity must be greater than zero.")
            if unit_cost < 0:
                raise ValueError("Purchase cost cannot be negative.")
            prod = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if not prod:
                raise ValueError(f"Product ID {pid} not found.")
            gst_rate = float(item.get("gst_rate", prod["gst_rate"])) if gst_enabled else 0.0
            line_sub = round(qty * unit_cost, 2)
            line_gst = round(line_sub * gst_rate / 100.0, 2)
            line_tot = round(line_sub + line_gst, 2)
            subtotal += line_sub
            gst_total += line_gst
            prepared.append({
                "product_id": pid,
                "product_name": prod["name"],
                "unit": prod["unit"],
                "quantity": round(qty, 3),
                "unit_cost": round(unit_cost, 2),
                "gst_rate": gst_rate,
                "line_total": line_tot,
            })

        total_amount = round(subtotal + gst_total, 2)
        if payment_mode == "Udhar":
            resolved_paid = min(total_amount, max(0.0, round(float(paid_amount or 0.0), 2)))
        else:
            resolved_paid = total_amount if paid_amount is None else min(total_amount, max(0.0, round(float(paid_amount), 2)))
        due_amount = round(max(0.0, total_amount - resolved_paid), 2)
        if due_amount > 0.01 and not supplier_id:
            raise ValueError("Please select a Supplier for credit/partial-payment purchases.")

        bill_no = _next_number(conn, "purchase_prefix", "purchase_seq")
        cur = conn.execute(
            """
            INSERT INTO purchases (
                bill_no, supplier_bill_no, purchase_date, supplier_id, supplier_name,
                subtotal, gst_amount, total_amount, payment_mode, paid_amount, due_amount,
                status, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (
                bill_no, supplier_bill_no.strip(), pdate, supplier_id,
                supplier_name.strip() or "Cash Supplier",
                round(subtotal, 2), round(gst_total, 2), total_amount,
                payment_mode, resolved_paid, due_amount, notes.strip(), now,
            ),
        )
        purchase_id = int(cur.lastrowid)

        for pit in prepared:
            conn.execute(
                """
                INSERT INTO purchase_items (
                    purchase_id, product_id, product_name, unit, quantity, unit_cost, gst_rate, line_total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    purchase_id, pit["product_id"], pit["product_name"], pit["unit"],
                    pit["quantity"], pit["unit_cost"], pit["gst_rate"], pit["line_total"],
                ),
            )
            prod = conn.execute("SELECT stock_qty, cost_price FROM products WHERE id = ?", (pit["product_id"],)).fetchone()
            old_qty = max(0.0, float(prod["stock_qty"]))
            old_cost = float(prod["cost_price"])
            new_qty = round(float(prod["stock_qty"]) + pit["quantity"], 3)

            new_cost = old_cost
            if update_cost_price and pit["unit_cost"] > 0:
                if old_qty > 0:
                    new_cost = round(((old_qty * old_cost) + (pit["quantity"] * pit["unit_cost"])) / (old_qty + pit["quantity"]), 2)
                else:
                    new_cost = pit["unit_cost"]

            conn.execute(
                "UPDATE products SET stock_qty = ?, cost_price = ?, updated_at = ? WHERE id = ?",
                (new_qty, new_cost, now, pit["product_id"]),
            )
            conn.execute(
                """
                INSERT INTO stock_movements (
                    product_id, product_name, movement_date, movement_type,
                    quantity_change, balance_after, ref_no, notes, created_at
                ) VALUES (?, ?, ?, 'PURCHASE', ?, ?, ?, ?, ?)
                """,
                (
                    pit["product_id"], pit["product_name"], pdate, pit["quantity"],
                    new_qty, bill_no, f"Purchased from {supplier_name}", now,
                ),
            )
    return purchase_id, bill_no


def cancel_purchase(purchase_id: int, db_path: str | Path | None = None) -> None:
    """Cancel a purchase bill and deduct back the restocked quantities."""
    now = datetime.now().isoformat(timespec="seconds")
    today_s = date.today().isoformat()
    with connect(db_path) as conn:
        pu = conn.execute("SELECT * FROM purchases WHERE id = ?", (purchase_id,)).fetchone()
        if not pu:
            raise ValueError("Purchase bill not found.")
        if pu["status"] == "cancelled":
            raise ValueError("Purchase bill is already cancelled.")
        items = conn.execute("SELECT * FROM purchase_items WHERE purchase_id = ?", (purchase_id,)).fetchall()
        conn.execute("UPDATE purchases SET status = 'cancelled' WHERE id = ?", (purchase_id,))
        for it in items:
            if it["product_id"] is None:
                continue
            prod = conn.execute("SELECT stock_qty FROM products WHERE id = ?", (it["product_id"],)).fetchone()
            if not prod:
                continue
            new_qty = round(float(prod["stock_qty"]) - float(it["quantity"]), 3)
            conn.execute(
                "UPDATE products SET stock_qty = ?, updated_at = ? WHERE id = ?",
                (new_qty, now, it["product_id"]),
            )
            conn.execute(
                """
                INSERT INTO stock_movements (
                    product_id, product_name, movement_date, movement_type,
                    quantity_change, balance_after, ref_no, notes, created_at
                ) VALUES (?, ?, ?, 'PURCHASE_CANCEL', ?, ?, ?, 'Purchase cancelled — stock reversed', ?)
                """,
                (it["product_id"], it["product_name"], today_s, -float(it["quantity"]), new_qty, pu["bill_no"], now),
            )


# ── EXPENSES ──────────────────────────────────────────────────────────────────

def add_expense(
    category: str,
    amount: float,
    payment_mode: str = "Cash",
    expense_date: str | None = None,
    description: str = "",
    db_path: str | Path | None = None,
) -> int:
    if float(amount) <= 0:
        raise ValueError("Expense amount must be greater than zero.")
    edate = expense_date or date.today().isoformat()
    now = datetime.now().isoformat(timespec="seconds")
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO expenses (expense_date, category, amount, payment_mode, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (edate, category, round(float(amount), 2), payment_mode, description.strip(), now),
        )
        return int(cur.lastrowid)


def delete_expense(expense_id: int, db_path: str | Path | None = None) -> None:
    with connect(db_path) as conn:
        conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))


# ── ANALYTICS / QUERY HELPERS ─────────────────────────────────────────────────

def get_sales_df(start_date: str | None = None, end_date: str | None = None, include_cancelled: bool = False, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM sales WHERE 1=1"
    params: list[Any] = []
    if not include_cancelled:
        sql += " AND status = 'active'"
    if start_date:
        sql += " AND sale_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND sale_date <= ?"
        params.append(end_date)
    sql += " ORDER BY sale_date DESC, id DESC"
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_sale_items_df(start_date: str | None = None, end_date: str | None = None, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = """
    SELECT si.*, s.sale_date, s.invoice_no, s.customer_name, s.payment_mode, s.supply_type
    FROM sale_items si
    JOIN sales s ON s.id = si.sale_id
    WHERE s.status = 'active'
    """
    params: list[Any] = []
    if start_date:
        sql += " AND s.sale_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND s.sale_date <= ?"
        params.append(end_date)
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_purchases_df(start_date: str | None = None, end_date: str | None = None, include_cancelled: bool = False, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM purchases WHERE 1=1"
    params: list[Any] = []
    if not include_cancelled:
        sql += " AND status = 'active'"
    if start_date:
        sql += " AND purchase_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND purchase_date <= ?"
        params.append(end_date)
    sql += " ORDER BY purchase_date DESC, id DESC"
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_expenses_df(start_date: str | None = None, end_date: str | None = None, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM expenses WHERE 1=1"
    params: list[Any] = []
    if start_date:
        sql += " AND expense_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND expense_date <= ?"
        params.append(end_date)
    sql += " ORDER BY expense_date DESC, id DESC"
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_payments_df(start_date: str | None = None, end_date: str | None = None, db_path: str | Path | None = None) -> pd.DataFrame:
    sql = """
    SELECT py.*, p.name AS party_name
    FROM payments py
    LEFT JOIN parties p ON p.id = py.party_id
    WHERE 1=1
    """
    params: list[Any] = []
    if start_date:
        sql += " AND py.payment_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND py.payment_date <= ?"
        params.append(end_date)
    sql += " ORDER BY py.payment_date DESC, py.id DESC"
    with connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_daily_cashbook(target_date: str, db_path: str | Path | None = None) -> dict[str, float]:
    """Compute day-end Galla summary for a single date."""
    sales = get_sales_df(target_date, target_date, db_path=db_path)
    expenses = get_expenses_df(target_date, target_date, db_path=db_path)
    payments = get_payments_df(target_date, target_date, db_path=db_path)
    purchases = get_purchases_df(target_date, target_date, db_path=db_path)
    settings = get_settings(db_path)

    opening_cash = float(settings.get("opening_cash") or 0.0)
    cash_sales = float(sales["cash_paid"].sum()) if not sales.empty else 0.0
    upi_sales = float(sales["upi_paid"].sum()) if not sales.empty else 0.0
    card_sales = float(sales["card_paid"].sum()) if not sales.empty else 0.0
    bank_sales = float(sales["bank_paid"].sum()) if not sales.empty else 0.0
    udhar_sales = float(sales["due_amount"].sum()) if not sales.empty else 0.0
    total_sales = float(sales["total_amount"].sum()) if not sales.empty else 0.0
    gross_profit = float(sales["gross_profit"].sum()) if not sales.empty else 0.0

    cash_jama_in = float(payments.loc[(payments["direction"] == "IN") & (payments["payment_mode"] == "Cash"), "amount"].sum()) if not payments.empty else 0.0
    upi_jama_in = float(payments.loc[(payments["direction"] == "IN") & (payments["payment_mode"] == "UPI"), "amount"].sum()) if not payments.empty else 0.0
    cash_paid_supp = float(payments.loc[(payments["direction"] == "OUT") & (payments["payment_mode"] == "Cash"), "amount"].sum()) if not payments.empty else 0.0

    cash_purchases = float(purchases.loc[purchases["payment_mode"] == "Cash", "paid_amount"].sum()) if not purchases.empty else 0.0
    cash_expenses = float(expenses.loc[expenses["payment_mode"] == "Cash", "amount"].sum()) if not expenses.empty else 0.0
    total_expenses = float(expenses["amount"].sum()) if not expenses.empty else 0.0

    expected_cash = round(opening_cash + cash_sales + cash_jama_in - cash_expenses - cash_purchases - cash_paid_supp, 2)
    return {
        "opening_cash": opening_cash,
        "total_sales": total_sales,
        "gross_profit": gross_profit,
        "net_profit": round(gross_profit - total_expenses, 2),
        "cash_sales": cash_sales,
        "upi_sales": upi_sales,
        "card_sales": card_sales,
        "bank_sales": bank_sales,
        "udhar_sales": udhar_sales,
        "cash_jama_in": cash_jama_in,
        "upi_jama_in": upi_jama_in,
        "cash_purchases": cash_purchases,
        "cash_paid_supp": cash_paid_supp,
        "cash_expenses": cash_expenses,
        "total_expenses": total_expenses,
        "expected_cash": expected_cash,
        "bill_count": int(len(sales)),
    }


def get_reorder_suggestions(lookback_days: int = 30, target_cover_days: int = 21, db_path: str | Path | None = None) -> pd.DataFrame:
    """Compute practical reorder advice from recent sales velocity."""
    prods = list_products(db_path=db_path)
    if prods.empty:
        return pd.DataFrame()
    start = (date.today() - timedelta(days=lookback_days)).isoformat()
    items = get_sale_items_df(start_date=start, db_path=db_path)

    if items.empty:
        sold_map: dict[int, float] = {}
    else:
        sold_map = items.groupby("product_id")["quantity"].sum().to_dict()

    rows = []
    for _, p in prods.iterrows():
        pid = int(p["id"])
        sold_qty = float(sold_map.get(pid, 0.0))
        daily_rate = sold_qty / max(1, lookback_days)
        stock = float(p["stock_qty"])
        days_left = round(stock / daily_rate, 1) if daily_rate > 0 else None
        target_stock = max(float(p["low_stock_limit"]) * 2, round(daily_rate * target_cover_days))
        suggested_order = max(0, int(round(target_stock - stock)))
        needs_order = stock <= float(p["low_stock_limit"]) or (days_left is not None and days_left <= 10)
        if needs_order:
            rows.append({
                "Item": p["name"],
                "Unit": p["unit"],
                "Current Stock": stock,
                "Low Limit": float(p["low_stock_limit"]),
                f"Sold ({lookback_days}d)": sold_qty,
                "Est. Days Left": days_left if days_left is not None else "—",
                "Suggested Order Qty": suggested_order,
                "Est. Order Cost": round(suggested_order * float(p["cost_price"]), 2),
            })
    return pd.DataFrame(rows)


def get_dead_stock(days: int = 45, db_path: str | Path | None = None) -> pd.DataFrame:
    """Find products sitting in stock with no sale in the last N days."""
    prods = list_products(db_path=db_path)
    if prods.empty:
        return pd.DataFrame()
    with connect(db_path) as conn:
        last_sale = conn.execute(
            """
            SELECT si.product_id, MAX(s.sale_date) AS last_sold
            FROM sale_items si
            JOIN sales s ON s.id = si.sale_id
            WHERE s.status = 'active'
            GROUP BY si.product_id
            """
        ).fetchall()
    last_map = {r["product_id"]: r["last_sold"] for r in last_sale}
    cutoff = date.today() - timedelta(days=days)
    rows = []
    for _, p in prods.iterrows():
        stock = float(p["stock_qty"])
        if stock <= 0:
            continue
        ls = last_map.get(int(p["id"]))
        if not ls or datetime.strptime(ls, "%Y-%m-%d").date() < cutoff:
            rows.append({
                "Item": p["name"],
                "Category": p["category"],
                "Stock": f"{stock:g} {p['unit']}",
                "Stock Value": round(stock * float(p["cost_price"]), 2),
                "Last Sold": ls or "Never",
            })
    return pd.DataFrame(rows)


# ── BACKUP, RESTORE & CLEAR DEMO DATA ─────────────────────────────────────────

EXPORT_TABLES = [
    "settings", "products", "parties", "sales", "sale_items",
    "purchases", "purchase_items", "stock_movements", "payments", "expenses",
]


def export_backup_json(db_path: str | Path | None = None) -> str:
    """Export entire database as a portable JSON backup string."""
    payload: dict[str, Any] = {
        "app": "VyaparDesk",
        "version": 1,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "tables": {},
    }
    with connect(db_path) as conn:
        for tbl in EXPORT_TABLES:
            rows = conn.execute(f"SELECT * FROM {tbl}").fetchall()
            payload["tables"][tbl] = [dict(r) for r in rows]
    return json.dumps(payload, indent=2, ensure_ascii=False)


def restore_backup_json(json_str: str, db_path: str | Path | None = None) -> dict[str, int]:
    """Restore entire database from a VyaparDesk JSON backup."""
    payload = json.loads(json_str)
    tables = payload.get("tables")
    if not isinstance(tables, dict):
        raise ValueError("Invalid backup file format.")

    counts: dict[str, int] = {}
    with connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF;")
        try:
            for tbl in EXPORT_TABLES:
                if tbl not in tables:
                    continue
                conn.execute(f"DELETE FROM {tbl}")
                rows = tables[tbl]
                if not rows:
                    counts[tbl] = 0
                    continue
                cols = list(rows[0].keys())
                placeholders = ", ".join(["?"] * len(cols))
                col_sql = ", ".join(cols)
                conn.executemany(
                    f"INSERT INTO {tbl} ({col_sql}) VALUES ({placeholders})",
                    [[r.get(c) for c in cols] for r in rows],
                )
                counts[tbl] = len(rows)
            for k, v in DEFAULT_SETTINGS.items():
                conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
        finally:
            conn.execute("PRAGMA foreign_keys = ON;")
    return counts


def clear_all_data(keep_settings: bool = True, db_path: str | Path | None = None) -> None:
    """Wipe all transactional & master data so a shop owner can start fresh."""
    with connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF;")
        try:
            for tbl in EXPORT_TABLES:
                if tbl == "settings" and keep_settings:
                    continue
                conn.execute(f"DELETE FROM {tbl}")
            if keep_settings:
                conn.execute(
                    "UPDATE settings SET value = '0' WHERE key = 'is_demo_data'"
                )
                conn.execute(
                    "UPDATE settings SET value = '1' WHERE key IN ('invoice_seq', 'purchase_seq')"
                )
        finally:
            conn.execute("PRAGMA foreign_keys = ON;")


# ── SAMPLE INDIAN SMB DATA ────────────────────────────────────────────────────

def seed_demo_data(db_path: str | Path | None = None) -> None:
    """Seed realistic Indian shop records (products, customers, suppliers, sales, purchases, expenses)."""
    rng = random.Random(2026)
    today = date.today()

    products_seed = [
        ("LED Bulb 9W (Pack of 2)", "Electrical", "packet", 110, 160, 42, 12, 12, "8539", "EL-001"),
        ("Ceiling Fan 1200mm", "Electrical", "pcs", 1450, 1990, 9, 4, 18, "8414", "EL-002"),
        ("Extension Board 4-Socket", "Electrical", "pcs", 240, 380, 4, 8, 18, "8536", "EL-003"),
        ("Mixer Grinder 750W", "Home Appliances", "pcs", 2150, 2999, 5, 3, 18, "8509", "HA-001"),
        ("Electric Kettle 1.5L", "Home Appliances", "pcs", 480, 749, 14, 5, 18, "8516", "HA-002"),
        ("USB-C Fast Charger 25W", "Electronics & Accessories", "pcs", 290, 499, 3, 10, 18, "8504", "EA-001"),
        ("Bluetooth Neckband", "Electronics & Accessories", "pcs", 420, 799, 0, 6, 18, "8518", "EA-002"),
        ("Copper Wire Coil 1.5mm", "Electrical", "box", 1320, 1680, 16, 5, 18, "8544", "EL-004"),
        ("Dry Iron 1000W", "Home Appliances", "pcs", 520, 795, 11, 4, 18, "8516", "HA-003"),
        ("AA Alkaline Battery (4pc)", "Electrical", "packet", 75, 120, 38, 10, 18, "8506", "EL-005"),
        ("Modular Switch 6A", "Electrical", "pcs", 38, 65, 85, 25, 18, "8536", "EL-006"),
        ("Voltage Stabilizer", "Home Appliances", "pcs", 1650, 2250, 6, 2, 18, "9032", "HA-004"),
        ("Immersion Heater Rod", "Home Appliances", "pcs", 290, 450, 15, 5, 18, "8516", "HA-005"),
        ("Table Lamp Rechargeable", "Electrical", "pcs", 340, 560, 7, 4, 12, "9405", "EL-007"),
    ]

    prod_ids: list[tuple[int, str, float, float, float]] = []
    for name, cat, unit, cost, sell, init_qty, low, gst, hsn, sku in products_seed:
        # Give higher initial stock so sales deduct down to realistic current levels
        opening = init_qty + (0 if init_qty == 0 else rng.randint(8, 22))
        pid = add_product(name, cat, unit, cost, sell, opening, low, gst, hsn, sku, db_path=db_path)
        prod_ids.append((pid, name, cost, sell, gst))

    customers_seed = [
        ("Ramesh Gupta", "9829011122", "Sector 4, Mansarovar", "", "Rajasthan", 0),
        ("Priya Verma", "9829022233", "Malviya Nagar", "", "Rajasthan", 0),
        ("Anil Jain Traders", "9829033344", "Johari Bazaar", "08AAFCJ1234A1Z2", "Rajasthan", 1500),
        ("Sunita Devi", "9829044455", "Vaishali Nagar", "", "Rajasthan", 0),
        ("Vikas Hardware", "9829055566", "Sodala", "", "Rajasthan", 800),
        ("Mehta Interiors", "9829066677", "C-Scheme", "08AABCM5555B1Z9", "Rajasthan", 0),
    ]
    cust_ids = []
    for name, ph, addr, gstin, st, ob in customers_seed:
        cid = add_party(name, "customer", ph, addr, gstin, st, ob, db_path=db_path)
        cust_ids.append((cid, name, ph))

    suppliers_seed = [
        ("Mahavir Electricals Wholesale", "9414011100", "Chandpole Bazaar", "08AABCM1111C1Z1", "Rajasthan", 0),
        ("Shree Ganesh Appliances Dist.", "9414022200", "Bapu Nagar", "08AADCS2222D1Z3", "Rajasthan", 4200),
        ("Delhi Cable & Tech Hub", "9811033300", "Bhagirath Palace, Delhi", "07AAACD3333E1Z8", "Delhi", 0),
    ]
    supp_ids = []
    for name, ph, addr, gstin, st, ob in suppliers_seed:
        sid = add_party(name, "supplier", ph, addr, gstin, st, ob, db_path=db_path)
        supp_ids.append((sid, name))

    # Add a few historical purchase bills (auto-add stock)
    for idx in range(6):
        s_id, s_name = rng.choice(supp_ids)
        p_date = (today - timedelta(days=rng.randint(15, 110))).isoformat()
        chosen = rng.sample(prod_ids[:10], k=2)
        p_items = [
            {"product_id": pid, "quantity": rng.randint(6, 15), "unit_cost": cost, "gst_rate": gst}
            for pid, _nm, cost, _sell, gst in chosen
        ]
        pay_mode = rng.choice(["Bank Transfer", "UPI", "Udhar", "Cash"])
        create_purchase(
            p_items, purchase_date=p_date, supplier_id=s_id, supplier_name=s_name,
            supplier_bill_no=f"SUP-{300 + idx}", payment_mode=pay_mode,
            paid_amount=0 if pay_mode == "Udhar" else None, gst_enabled=True,
            update_cost_price=False, notes="Sample restock", db_path=db_path,
        )

    # Seed ~55 sales over the past 120 days (with higher sales in the last 30 days & today)
    sale_dates = [today - timedelta(days=rng.randint(1, 120)) for _ in range(52)]
    sale_dates.extend([today, today, today])  # Ensure today has live numbers
    sale_dates.sort()

    for sd in sale_dates:
        # Leave Voltage Stabilizer (index 11) and Table Lamp (index 13) untouched for dead stock demo
        pool = [p for i, p in enumerate(prod_ids) if i not in (6, 11, 13)]
        n_lines = rng.choice([1, 1, 2, 2, 3])
        chosen = rng.sample(pool, k=n_lines)
        items = []
        for pid, _nm, _cost, sell, gst in chosen:
            qty = rng.choice([1, 1, 2, 3])
            disc = rng.choice([0, 0, 0, 5, 10])
            items.append({"product_id": pid, "quantity": qty, "unit_price": sell, "discount_pct": disc, "gst_rate": gst})

        is_walkin = rng.random() < 0.42
        if is_walkin:
            cid, cname, cphone = None, "Walk-in Customer", ""
            pmode = rng.choice(["Cash", "UPI", "UPI", "Card"])
            paid = None
        else:
            cid, cname, cphone = rng.choice(cust_ids)
            pmode = rng.choice(["UPI", "Cash", "Udhar", "Bank Transfer", "UPI"])
            paid = 0.0 if pmode == "Udhar" else None

        try:
            create_sale(
                items, sale_date=sd.isoformat(), customer_id=cid, customer_name=cname,
                customer_phone=cphone, payment_mode=pmode, paid_amount=paid,
                gst_enabled=True, supply_type="intra", allow_negative_stock=False,
                db_path=db_path,
            )
        except ValueError:
            # Skip gracefully if demo item runs low
            continue

    # Record proper stock adjustment rows so stock_movements audit log reconciles 100%
    for nm, target in [("Bluetooth Neckband", 0), ("USB-C Fast Charger 25W", 3), ("Extension Board 4-Socket", 4)]:
        with connect(db_path) as conn:
            row = conn.execute("SELECT id, stock_qty FROM products WHERE name = ?", (nm,)).fetchone()
        if row:
            delta = round(float(target) - float(row["stock_qty"]), 3)
            if delta != 0:
                adjust_stock(
                    int(row["id"]), delta, "ADJUST_OUT" if delta < 0 else "ADJUST_IN",
                    "Sample low/out-of-stock showcase", (today - timedelta(days=2)).isoformat(), db_path=db_path
                )

    # Record a sample partial Jama payment from a customer
    record_payment(cust_ids[2][0], "customer", 1000.0, "UPI", (today - timedelta(days=3)).isoformat(), "Partial udhar received", db_path=db_path)

    # Seed daily expenses
    expense_seed = [
        ("Shop Rent", 12000, "Bank Transfer", 25, "Monthly shop rent"),
        ("Electricity", 2850, "UPI", 18, "Shop electricity bill"),
        ("Staff Salary", 15000, "Cash", 15, "Helper monthly salary"),
        ("Transport / Bhada", 650, "Cash", 9, "Tempo delivery from Chandpole"),
        ("Packaging", 420, "Cash", 6, "Carry bags & tape"),
        ("Tea / Refreshments", 180, "Cash", 2, "Staff & customer tea"),
        ("Phone / Internet", 599, "UPI", 1, "Shop broadband"),
        ("Tea / Refreshments", 120, "Cash", 0, "Morning tea"),
    ]
    for cat, amt, mode, days_ago, desc in expense_seed:
        add_expense(cat, amt, mode, (today - timedelta(days=days_ago)).isoformat(), desc, db_path=db_path)

    update_settings({"is_demo_data": "1"}, db_path=db_path)
