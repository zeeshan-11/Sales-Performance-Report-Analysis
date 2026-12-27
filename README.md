# VyaparDesk — Simple Sales, Stock & Khata App for Indian SMBs

A clean, mobile-friendly **Streamlit** app built for **Indian small and medium business owners** (general stores, electrical, electronics, hardware, clothing, wholesalers, etc.) to record **sales, stock, purchases, udhar (party khata), and daily expenses** — without needing technical knowledge.

---

## Features Built for Indian Businesses

- **🧾 Quick Sale Entry (`New Bill`)**
  - Add multiple items in seconds with live available stock shown.
  - **Automatically deducts stock** on save (prevents overselling by default).
  - Supports **Cash, UPI, Card, Bank Transfer, Udhar (Credit), and Split Payments**.
  - Optional **GST** (`0%, 5%, 12%, 18%, 28%`) with auto **CGST + SGST** (same state) vs **IGST** (other state).
  - Instant **₹ receipt preview**, printable HTML/PDF invoice, and **1-tap WhatsApp bill share**.
- **📦 Purchase / Restock Entry (`Stock In`)**
  - Record supplier bills to **automatically add stock** and update weighted-average cost price.
  - Track supplier credit payables (*Dena Hai*) and cancel/reverse mistakes safely.
- **📋 Stock / Inventory (`Maal`)**
  - Track items with units (`pcs, kg, g, litre, packet, box, dozen`), cost, MRP, GST %, HSN code, and low-stock alert limits.
  - Status badges (`🟢 OK`, `🟡 Low`, `🔴 Out`), stock adjustments (*Damaged, Expired, Personal Use, Return*), full movement audit log, and **CSV/Excel bulk import**.
- **📒 Party Khata (`Udhar`)**
  - Track Customer *Lena Hai* and Supplier *Dena Hai* balances automatically.
  - Record partial `Jama` payments, view running-balance ledgers, and send **1-tap WhatsApp payment reminders**.
- **💸 Daily Expenses & Cashbook (`Kharcha / Galla`)**
  - Track rent, electricity, staff salary, transport (*bhada*), chai, etc.
  - Automatic day-end **Cash in Galla** calculator and **real Net Profit** (`Gross Profit − Expenses`).
- **📊 Reports & CA-Ready Excel Export**
  - Indian **₹ numbering** (`en-IN`: Lakhs/Crores) & **Financial Year** (`Apr–Mar`) filters.
  - Top-selling items, slow/dead stock (45+ days), smart **reorder qty suggestions**, and **GST Slab/HSN summary**.
  - **1-click multi-sheet Excel report** with live `SUM` / `SUMIF` formulas.
- **🌐 Easy for Non-Tech Owners**
  - **English / English + Hinglish** toggle, optional **4-digit PIN lock**, sample Indian shop data on first run, **1-click JSON Backup & Restore**, and **Clear Sample Data** button.

---

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens automatically in your browser (works on laptop or phone on the same Wi-Fi).

---

## Deploy Free on Streamlit Community Cloud

1. Push this folder to a **GitHub repository** (note: `.gitignore` excludes `data/*.db` so private shop data is not committed).
2. Go to [https://share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app** → pick your repository → set **Main file path** to `app.py` → click **Deploy**.
4. Open the generated `https://your-app.streamlit.app` link on any phone or shop PC and add it to the home screen.

> **Important Cloud Data Note:** Streamlit Community Cloud uses temporary storage that can reset when the app restarts/redeploys. Always download your **Backup (JSON)** regularly from **Settings & Backup** (and restore it anytime with 1 click). For permanent multi-device cloud storage, connect `db.py` to PostgreSQL / Supabase.

---

## Project Files

```text
├── app.py                        # Main Streamlit application (8 pages)
├── db.py                         # SQLite database, atomic stock/khata logic, demo data, backup/restore
├── utils.py                      # ₹ / en-IN formatting, Indian FY, WhatsApp URLs, HTML receipt builder
├── reports.py                    # Multi-sheet CA-ready Excel export (live openpyxl formulas)
├── translations.py               # English & Hinglish UI labels
├── .streamlit/config.toml        # Clean teal theme & server config
├── requirements.txt              # Python packages for local & Streamlit Cloud
└── .gitignore                    # Excludes local DBs & cache files
```

*(Original analytics files `sales_analysis.py`, `Sales_Dashboard.jsx`, `sales_data.csv`, and `Sales_Performance_Analysis.xlsx` are preserved in this folder for reference.)*
