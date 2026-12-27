"""
Sales Performance Analysis
===========================
Analyzes historical sales data to identify trends, seasonality, customer
preferences. Generates insights for forecasting and marketing optimization.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from datetime import datetime, timedelta
import json
import os

OUT_DIR = "/home/claude/output"
os.makedirs(OUT_DIR, exist_ok=True)
np.random.seed(42)

# ── 1. GENERATE REALISTIC SAMPLE DATA ────────────────────────────────────────

def generate_sales_data(n_records=5000):
    start = datetime(2022, 1, 1)
    end = datetime(2025, 12, 31)
    days = (end - start).days

    dates = [start + timedelta(days=np.random.randint(0, days)) for _ in range(n_records)]

    products = {
        'Laptop':       {'base': 999, 'std': 200, 'weight': 0.15},
        'Smartphone':   {'base': 699, 'std': 150, 'weight': 0.20},
        'Headphones':   {'base': 149, 'std': 40,  'weight': 0.18},
        'Tablet':       {'base': 449, 'std': 100, 'weight': 0.12},
        'Smartwatch':   {'base': 299, 'std': 60,  'weight': 0.13},
        'Charger':      {'base': 29,  'std': 10,  'weight': 0.10},
        'Keyboard':     {'base': 79,  'std': 20,  'weight': 0.07},
        'Monitor':      {'base': 349, 'std': 80,  'weight': 0.05},
    }

    regions = ['North', 'South', 'East', 'West']
    channels = ['Online', 'Retail', 'Wholesale']
    segments = ['Consumer', 'Business', 'Enterprise']

    product_names = list(products.keys())
    weights = [products[p]['weight'] for p in product_names]

    chosen_products = np.random.choice(product_names, size=n_records, p=weights)

    records = []
    for i, (date, prod) in enumerate(zip(dates, chosen_products)):
        info = products[prod]
        month = date.month
        year = date.year

        # Seasonality: Q4 holiday boost, summer dip
        seasonal = 1.0
        if month in [11, 12]:
            seasonal = 1.35
        elif month == 10:
            seasonal = 1.15
        elif month in [1, 2]:
            seasonal = 0.85
        elif month in [6, 7]:
            seasonal = 0.92

        # Year-over-year growth ~8%
        yoy_growth = 1.0 + 0.08 * (year - 2022)

        price = max(10, np.random.normal(info['base'], info['std'])) * seasonal * yoy_growth
        qty = max(1, int(np.random.exponential(3) + 1))
        discount = np.random.choice([0, 0.05, 0.10, 0.15, 0.20], p=[0.40, 0.25, 0.20, 0.10, 0.05])

        # Marketing spend correlated loosely with season
        marketing = round(np.random.uniform(50, 500) * seasonal, 2)

        cost_ratio = np.random.uniform(0.45, 0.65)

        revenue = round(price * qty * (1 - discount), 2)
        cost = round(revenue * cost_ratio, 2)
        profit = round(revenue - cost, 2)

        records.append({
            'Order_ID':       f'ORD-{10000 + i}',
            'Date':           date.strftime('%Y-%m-%d'),
            'Product':        prod,
            'Category':       'Electronics',
            'Region':         np.random.choice(regions),
            'Channel':        np.random.choice(channels, p=[0.50, 0.35, 0.15]),
            'Customer_Segment': np.random.choice(segments, p=[0.55, 0.30, 0.15]),
            'Quantity':       qty,
            'Unit_Price':     round(price, 2),
            'Discount':       discount,
            'Revenue':        revenue,
            'Cost':           cost,
            'Profit':         profit,
            'Marketing_Spend': marketing,
        })

    df = pd.DataFrame(records)
    df['Date'] = pd.to_datetime(df['Date'])
    df.sort_values('Date', inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


# ── 2. ANALYSIS FUNCTIONS ────────────────────────────────────────────────────

def sales_trend_analysis(df):
    monthly = df.set_index('Date').resample('ME').agg(
        Revenue=('Revenue', 'sum'),
        Profit=('Profit', 'sum'),
        Orders=('Order_ID', 'count'),
        Avg_Order_Value=('Revenue', 'mean')
    ).reset_index()

    monthly['Revenue_MA3'] = monthly['Revenue'].rolling(3).mean()
    monthly['Revenue_MA6'] = monthly['Revenue'].rolling(6).mean()
    monthly['MoM_Growth'] = monthly['Revenue'].pct_change() * 100
    monthly['YoY_Growth'] = monthly['Revenue'].pct_change(12) * 100
    return monthly


def seasonality_analysis(df):
    df = df.copy()
    df['Month'] = df['Date'].dt.month
    df['Month_Name'] = df['Date'].dt.strftime('%b')
    df['Quarter'] = df['Date'].dt.quarter
    df['Year'] = df['Date'].dt.year
    df['DayOfWeek'] = df['Date'].dt.day_name()

    monthly_avg = df.groupby('Month').agg(
        Avg_Revenue=('Revenue', 'mean'),
        Total_Revenue=('Revenue', 'sum'),
        Avg_Orders=('Order_ID', 'count')
    ).reset_index()

    quarterly = df.groupby(['Year', 'Quarter']).agg(
        Revenue=('Revenue', 'sum'),
        Profit=('Profit', 'sum')
    ).reset_index()

    return monthly_avg, quarterly, df


def customer_segmentation(df):
    seg = df.groupby('Customer_Segment').agg(
        Total_Revenue=('Revenue', 'sum'),
        Total_Profit=('Profit', 'sum'),
        Avg_Order_Value=('Revenue', 'mean'),
        Order_Count=('Order_ID', 'count'),
        Avg_Discount=('Discount', 'mean')
    ).reset_index()

    seg['Revenue_Share'] = (seg['Total_Revenue'] / seg['Total_Revenue'].sum() * 100).round(1)
    seg['Profit_Margin'] = (seg['Total_Profit'] / seg['Total_Revenue'] * 100).round(1)

    region_seg = df.groupby(['Region', 'Customer_Segment']).agg(
        Revenue=('Revenue', 'sum')
    ).reset_index()

    return seg, region_seg


def marketing_roi(df):
    df = df.copy()
    df['Month'] = df['Date'].dt.to_period('M')

    monthly_mkt = df.groupby('Month').agg(
        Revenue=('Revenue', 'sum'),
        Marketing_Spend=('Marketing_Spend', 'sum'),
        Profit=('Profit', 'sum')
    ).reset_index()

    monthly_mkt['ROI'] = ((monthly_mkt['Revenue'] - monthly_mkt['Marketing_Spend']) / monthly_mkt['Marketing_Spend'] * 100).round(1)
    monthly_mkt['ROAS'] = (monthly_mkt['Revenue'] / monthly_mkt['Marketing_Spend']).round(2)

    channel_mkt = df.groupby('Channel').agg(
        Revenue=('Revenue', 'sum'),
        Marketing_Spend=('Marketing_Spend', 'sum'),
        Profit=('Profit', 'sum'),
        Orders=('Order_ID', 'count')
    ).reset_index()
    channel_mkt['ROAS'] = (channel_mkt['Revenue'] / channel_mkt['Marketing_Spend']).round(2)
    channel_mkt['CAC'] = (channel_mkt['Marketing_Spend'] / channel_mkt['Orders']).round(2)

    return monthly_mkt, channel_mkt


def product_analysis(df):
    prod = df.groupby('Product').agg(
        Revenue=('Revenue', 'sum'),
        Profit=('Profit', 'sum'),
        Units_Sold=('Quantity', 'sum'),
        Avg_Price=('Unit_Price', 'mean'),
        Orders=('Order_ID', 'count')
    ).reset_index()
    prod['Profit_Margin'] = (prod['Profit'] / prod['Revenue'] * 100).round(1)
    prod.sort_values('Revenue', ascending=False, inplace=True)
    return prod


# ── 3. VISUALIZATION ─────────────────────────────────────────────────────────

COLORS = ['#2563eb', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#f97316']
sns.set_theme(style='whitegrid', font_scale=1.1)

def plot_revenue_trend(monthly):
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.bar(monthly['Date'], monthly['Revenue'], color=COLORS[0], alpha=0.35, label='Monthly Revenue', width=25)
    ax.plot(monthly['Date'], monthly['Revenue_MA3'], color=COLORS[3], lw=2.5, label='3-Month MA')
    ax.plot(monthly['Date'], monthly['Revenue_MA6'], color=COLORS[4], lw=2.5, ls='--', label='6-Month MA')
    ax.set_title('Revenue Trend with Moving Averages', fontsize=16, fontweight='bold')
    ax.set_ylabel('Revenue ($)')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x/1000:.0f}K'))
    ax.legend()
    plt.tight_layout()
    fig.savefig(f'{OUT_DIR}/01_revenue_trend.png', dpi=150)
    plt.close()

def plot_seasonality(monthly_avg, df_with_month):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    month_order = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
    month_rev = df_with_month.groupby('Month_Name')['Revenue'].sum().reindex(month_order)
    axes[0].bar(month_rev.index, month_rev.values, color=COLORS[:12])
    axes[0].set_title('Total Revenue by Month', fontsize=14, fontweight='bold')
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x/1e6:.1f}M'))
    axes[0].tick_params(axis='x', rotation=45)

    day_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
    day_rev = df_with_month.groupby('DayOfWeek')['Revenue'].mean().reindex(day_order)
    axes[1].bar(day_rev.index, day_rev.values, color=COLORS[2])
    axes[1].set_title('Avg Revenue by Day of Week', fontsize=14, fontweight='bold')
    axes[1].yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
    axes[1].tick_params(axis='x', rotation=45)

    plt.tight_layout()
    fig.savefig(f'{OUT_DIR}/02_seasonality.png', dpi=150)
    plt.close()

def plot_customer_segments(seg):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].pie(seg['Total_Revenue'], labels=seg['Customer_Segment'],
                autopct='%1.1f%%', colors=COLORS[:3], startangle=90, textprops={'fontsize': 12})
    axes[0].set_title('Revenue by Customer Segment', fontsize=14, fontweight='bold')

    x = np.arange(len(seg))
    axes[1].bar(x - 0.15, seg['Avg_Order_Value'], 0.3, label='Avg Order Value', color=COLORS[0])
    axes[1].bar(x + 0.15, seg['Profit_Margin'] * 10, 0.3, label='Profit Margin (×10)', color=COLORS[2])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(seg['Customer_Segment'])
    axes[1].set_title('Segment Performance', fontsize=14, fontweight='bold')
    axes[1].legend()
    plt.tight_layout()
    fig.savefig(f'{OUT_DIR}/03_customer_segments.png', dpi=150)
    plt.close()

def plot_products(prod):
    fig, ax = plt.subplots(figsize=(14, 5))
    bars = ax.barh(prod['Product'], prod['Revenue'], color=COLORS[:len(prod)])
    ax.set_title('Revenue by Product', fontsize=16, fontweight='bold')
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x/1e6:.1f}M'))
    for bar, margin in zip(bars, prod['Profit_Margin']):
        ax.text(bar.get_width() + 5000, bar.get_y() + bar.get_height()/2,
                f'{margin:.1f}% margin', va='center', fontsize=10)
    plt.tight_layout()
    fig.savefig(f'{OUT_DIR}/04_products.png', dpi=150)
    plt.close()

def plot_marketing_roi(monthly_mkt, channel_mkt):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].bar(channel_mkt['Channel'], channel_mkt['ROAS'], color=COLORS[:3])
    axes[0].set_title('ROAS by Channel', fontsize=14, fontweight='bold')
    axes[0].set_ylabel('Return on Ad Spend')
    for i, v in enumerate(channel_mkt['ROAS']):
        axes[0].text(i, v + 0.1, f'{v:.1f}x', ha='center', fontweight='bold')

    axes[1].bar(channel_mkt['Channel'], channel_mkt['CAC'], color=COLORS[3:6])
    axes[1].set_title('Customer Acquisition Cost by Channel', fontsize=14, fontweight='bold')
    axes[1].set_ylabel('CAC ($)')
    for i, v in enumerate(channel_mkt['CAC']):
        axes[1].text(i, v + 0.5, f'${v:.0f}', ha='center', fontweight='bold')
    plt.tight_layout()
    fig.savefig(f'{OUT_DIR}/05_marketing_roi.png', dpi=150)
    plt.close()

def plot_forecasting(monthly):
    fig, ax = plt.subplots(figsize=(14, 5))
    rev = monthly['Revenue'].values
    x = np.arange(len(rev))
    z = np.polyfit(x, rev, 2)
    poly = np.poly1d(z)

    future_x = np.arange(len(rev), len(rev) + 6)
    forecast = poly(future_x)

    ax.plot(monthly['Date'], rev, 'o-', color=COLORS[0], label='Actual Revenue', markersize=4)
    future_dates = pd.date_range(monthly['Date'].iloc[-1] + pd.DateOffset(months=1), periods=6, freq='ME')
    ax.plot(future_dates, forecast, 's--', color=COLORS[3], label='Forecast (Polynomial)', markersize=6)
    ax.fill_between(future_dates, forecast * 0.9, forecast * 1.1, alpha=0.15, color=COLORS[3])
    ax.set_title('Revenue Forecast (Next 6 Months)', fontsize=16, fontweight='bold')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x/1000:.0f}K'))
    ax.legend()
    plt.tight_layout()
    fig.savefig(f'{OUT_DIR}/06_forecast.png', dpi=150)
    plt.close()


# ── 4. RUN ANALYSIS ──────────────────────────────────────────────────────────

print("Generating sales data...")
df = generate_sales_data(5000)
df.to_csv(f'{OUT_DIR}/sales_data.csv', index=False)

print("Running trend analysis...")
monthly = sales_trend_analysis(df)

print("Running seasonality analysis...")
monthly_avg, quarterly, df_seasonal = seasonality_analysis(df)

print("Running customer segmentation...")
seg, region_seg = customer_segmentation(df)

print("Running marketing ROI analysis...")
monthly_mkt, channel_mkt = marketing_roi(df)

print("Running product analysis...")
prod = product_analysis(df)

print("Generating visualizations...")
plot_revenue_trend(monthly)
plot_seasonality(monthly_avg, df_seasonal)
plot_customer_segments(seg)
plot_products(prod)
plot_marketing_roi(monthly_mkt, channel_mkt)
plot_forecasting(monthly)

# ── 5. SUMMARY STATS ─────────────────────────────────────────────────────────

summary = {
    'total_revenue': f"${df['Revenue'].sum():,.0f}",
    'total_profit': f"${df['Profit'].sum():,.0f}",
    'avg_profit_margin': f"{(df['Profit'].sum() / df['Revenue'].sum() * 100):.1f}%",
    'total_orders': len(df),
    'avg_order_value': f"${df['Revenue'].mean():,.0f}",
    'top_product': prod.iloc[0]['Product'],
    'top_segment': seg.sort_values('Total_Revenue', ascending=False).iloc[0]['Customer_Segment'],
    'best_channel_roas': channel_mkt.sort_values('ROAS', ascending=False).iloc[0]['Channel'],
    'peak_month': 'November/December (Holiday Season)',
    'yoy_growth': f"{monthly['YoY_Growth'].dropna().mean():.1f}%",
}

with open(f'{OUT_DIR}/summary_stats.json', 'w') as f:
    json.dump(summary, f, indent=2)

print("\n" + "="*60)
print("  SALES PERFORMANCE ANALYSIS — KEY FINDINGS")
print("="*60)
for k, v in summary.items():
    print(f"  {k.replace('_',' ').title():30s}: {v}")
print("="*60)
print(f"\nAll outputs saved to {OUT_DIR}/")
print("Files: sales_data.csv, 6 chart PNGs, summary_stats.json")
