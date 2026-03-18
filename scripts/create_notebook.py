import nbformat as nbf
import os

nb = nbf.v4.new_notebook()

text0 = """# AAPLUSDT TradFi Perpetual Analysis (BitMEX)
This notebook analyzes the Quote Spreads and Funding Rates for the AAPLUSDT perpetual swap on BitMEX. 
Instead of basic candle data, we dive deep into the micro mechanics specific to BitMEX!
"""

code1 = """import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import glob

# Formatting options
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_context("notebook")
pd.set_option('display.float_format', lambda x: '%.6f' % x)
"""

text2 = "## 1. Load Orderbook L1 Snapshot (Quotes)"
code2 = """# Load quote data (L1 Orderbook)
quote_files = glob.glob("../data/raw/AAPLUSDT_quotes_last_*.csv")
if quote_files:
    quotes_df = pd.read_csv(quote_files[-1], parse_dates=['timestamp'], index_col='timestamp')
    print(f"Loaded {len(quotes_df)} quote snapshots.")
    display(quotes_df.head(3))
else:
    print("No quote data found. Please run fetch_quotes.py first.")
"""

text3 = "## 2. Spread Analysis\nWe calculate the quoted spread (`Ask - Bid`) to understand real-time liquidity and execution costs."
code3 = """if 'quotes_df' in locals() and not quotes_df.empty:
    # Calculate Spread (Notional)
    quotes_df['spread'] = quotes_df['askPrice'] - quotes_df['bidPrice']
    
    # Calculate Spread (Basis Points)
    quotes_df['spread_bps'] = (quotes_df['spread'] / ((quotes_df['askPrice'] + quotes_df['bidPrice']) / 2)) * 10000
    
    plt.figure(figsize=(14, 5))
    quotes_df['spread_bps'].plot(color='#2E86AB', linewidth=0.8)
    plt.title('AAPLUSDT Real-time Bid-Ask Spread (Basis Points)', fontsize=14)
    plt.ylabel('Spread (BPS)')
    plt.xlabel('Time')
    plt.show()
    
    print(f"Average Spread: {quotes_df['spread_bps'].mean():.2f} bps")
"""

text4 = "## 3. Perpetual Funding Rate Analysis\nThe Funding Rate anchors the Perpetual Mark Price to the underlying Index Price."
code4 = """funding_files = glob.glob("../data/raw/AAPLUSDT_funding.csv")
if funding_files:
    funding_df = pd.read_csv(funding_files[-1], parse_dates=['timestamp'], index_col='timestamp')
    print(f"Loaded {len(funding_df)} funding epochs.")
    
    if 'fundingRate' in funding_df.columns:
        plt.figure(figsize=(14, 5))
        # Multiply by 3 to get the annualized daily rate roughly 
        # (Assuming BitMEX standard 8-hour funding windows for this product)
        funding_df['fundingRateDaily'] = funding_df['fundingRate'] * 3 * 100 
        
        funding_df['fundingRateDaily'].plot(color='#D64933', linewidth=1.5)
        plt.title('AAPLUSDT Daily Funding Rate (%)', fontsize=14)
        plt.ylabel('Daily Rate (%)')
        plt.xlabel('Date')
        plt.axhline(0, color='black', alpha=0.5, linestyle='--')
        plt.show()
else:
    print("No funding data found. Please run fetch_funding.py first.")
"""

nb['cells'] = [
    nbf.v4.new_markdown_cell(text0),
    nbf.v4.new_code_cell(code1),
    nbf.v4.new_markdown_cell(text2),
    nbf.v4.new_code_cell(code2),
    nbf.v4.new_markdown_cell(text3),
    nbf.v4.new_code_cell(code3),
    nbf.v4.new_markdown_cell(text4),
    nbf.v4.new_code_cell(code4)
]

os.makedirs("../notebooks", exist_ok=True)
with open("../notebooks/analysis.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Created notebooks/analysis.ipynb successfully!")
