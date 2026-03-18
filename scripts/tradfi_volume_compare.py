#!/usr/bin/env python3
"""
BitMEX TradFi Perpetual Volume Comparison

Fetches all historical daily data for TradFi perpetual futures on BitMEX
(AAPL, TSLA, AMZN, MSFT, GOOGL, META, NVDA) and generates volume comparison
charts and a summary CSV.

Public API only — no API keys required.

Usage:
    python scripts/tradfi_volume_compare.py
"""

import os
import time
import math
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from datetime import timedelta
from bitmex import bitmex
from tqdm import tqdm

# --- Constants ---
TRADFI_ROOTS = {"AAPL", "TSLA", "AMZN", "MSFT", "GOOGL", "META", "NVDA"}
OUTPUT_DIR = "output"
DATA_DIR = "data/raw"
BIN_SIZE = "1d"
BATCH_SIZE = 750
SLEEP_SEC = 1.2

# Consistent colors across all charts
COLORS = {root: color for root, color in zip(
    sorted(TRADFI_ROOTS), plt.cm.tab10.colors
)}


def discover_tradfi_symbols(client):
    """Query BitMEX for active TradFi USDT perpetual symbols."""
    print("Discovering TradFi perpetual symbols...")
    try:
        instruments = client.Instrument.Instrument_getActive().result()[0]
        symbols = []
        for inst in instruments:
            root = inst.get("rootSymbol", "")
            if root in TRADFI_ROOTS and inst["symbol"].endswith("USDT"):
                symbols.append(inst["symbol"])
        if symbols:
            print(f"  Found via API: {sorted(symbols)}")
            return sorted(symbols)
    except Exception as e:
        print(f"  Warning: could not query instruments: {e}")

    # Fallback to hardcoded list
    fallback = sorted(f"{r}USDT" for r in TRADFI_ROOTS)
    print(f"  Using fallback list: {fallback}")
    return fallback


def fetch_daily_ohlcv(client, symbol):
    """
    Fetch all historical daily OHLCV data for a symbol.
    Adapted from fetch_aapl.py pagination pattern.
    Saves CSV to data/raw/{symbol}_1d.csv.
    """
    print(f"\nFetching {symbol} ({BIN_SIZE})...")

    # Get oldest data point
    try:
        oldest_data = client.Trade.Trade_getBucketed(
            symbol=symbol, binSize=BIN_SIZE, count=1, reverse=False
        ).result()[0]
    except Exception as e:
        print(f"  Error: '{symbol}' may not exist. {e}")
        return None

    if not oldest_data:
        print(f"  No data for {symbol}.")
        return None

    oldest_point = oldest_data[0]["timestamp"]

    # Get newest data point
    newest_data = client.Trade.Trade_getBucketed(
        symbol=symbol, binSize=BIN_SIZE, count=1, reverse=True
    ).result()[0]
    newest_point = newest_data[0]["timestamp"]

    # Calculate pagination
    binsizes = {"1m": 1, "5m": 5, "1h": 60, "1d": 1440}
    delta_min = (newest_point - oldest_point).total_seconds() / 60
    available_data = math.ceil(delta_min / binsizes[BIN_SIZE])
    rounds = math.ceil(available_data / BATCH_SIZE)

    print(f"  Range: {oldest_point.date()} -> {newest_point.date()} "
          f"(~{available_data} points, {rounds} API calls)")

    all_data = []
    if rounds > 0:
        for round_num in tqdm(range(rounds + 1), desc=f"  {symbol}"):
            time.sleep(SLEEP_SEC)
            new_time = oldest_point + timedelta(
                minutes=round_num * BATCH_SIZE * binsizes[BIN_SIZE]
            )
            if new_time > newest_point:
                break
            try:
                data = client.Trade.Trade_getBucketed(
                    symbol=symbol,
                    binSize=BIN_SIZE,
                    count=BATCH_SIZE,
                    startTime=new_time,
                ).result()[0]
                if not data:
                    break
                all_data.extend(data)
            except Exception as e:
                print(f"  Stopped at {new_time}: {e}")
                break

    df = pd.DataFrame(all_data)
    if df.empty:
        print(f"  No data returned for {symbol}.")
        return None

    df.drop_duplicates(subset=["timestamp"], inplace=True)
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)

    csv_path = os.path.join(DATA_DIR, f"{symbol}_{BIN_SIZE}.csv")
    df.to_csv(csv_path)
    print(f"  Saved {len(df)} rows -> {csv_path}")
    return df


def combine_data(symbol_dfs):
    """Merge per-symbol DataFrames into long format."""
    frames = []
    for symbol, df in symbol_dfs.items():
        tmp = df.reset_index()[["timestamp", "volume", "turnover", "foreignNotional", "trades"]].copy()
        tmp["symbol"] = symbol
        frames.append(tmp)
    combined = pd.concat(frames, ignore_index=True)
    combined["timestamp"] = pd.to_datetime(combined["timestamp"])
    return combined


def compute_summary(combined):
    """Compute per-symbol volume statistics."""
    summary = combined.groupby("symbol").agg(
        total_volume=("volume", "sum"),
        total_notional_usd=("foreignNotional", "sum"),
        avg_daily_volume=("volume", "mean"),
        avg_daily_notional_usd=("foreignNotional", "mean"),
        total_trades=("trades", "sum"),
        first_date=("timestamp", "min"),
        last_date=("timestamp", "max"),
        trading_days=("timestamp", "count"),
    )
    total = summary["total_notional_usd"].sum()
    summary["market_share_pct"] = (summary["total_notional_usd"] / total * 100).round(2)
    summary.sort_values("total_notional_usd", ascending=False, inplace=True)
    return summary


def _symbol_color(symbol):
    """Get consistent color for a symbol."""
    root = symbol.replace("USDT", "")
    return COLORS.get(root, "gray")


def _fmt_usd(x, _=None):
    """Format a USD value with K/M/B suffixes."""
    if abs(x) >= 1e9:
        return f"${x / 1e9:.1f}B"
    if abs(x) >= 1e6:
        return f"${x / 1e6:.1f}M"
    if abs(x) >= 1e3:
        return f"${x / 1e3:.0f}K"
    return f"${x:,.0f}"


def plot_cumulative_bar(summary):
    """Horizontal bar chart of total turnover (USDT) by symbol."""
    fig, ax = plt.subplots(figsize=(12, 7))
    s = summary.sort_values("total_notional_usd")
    colors = [_symbol_color(sym) for sym in s.index]
    bars = ax.barh(s.index, s["total_notional_usd"], color=colors)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_fmt_usd))
    ax.bar_label(bars, fmt=lambda x: _fmt_usd(x), padding=5)
    ax.set_xlabel("Total Notional Volume (USD)")
    ax.set_title("BitMEX TradFi Perps — Total Cumulative Turnover")
    plt.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "volume_cumulative_bar.png"), dpi=150)
    plt.close(fig)
    print("  Saved volume_cumulative_bar.png")


def plot_daily_lines(combined):
    """Line chart of daily volume over time, with 7-day rolling average."""
    fig, ax = plt.subplots(figsize=(14, 7))
    for symbol in sorted(combined["symbol"].unique()):
        subset = combined[combined["symbol"] == symbol].sort_values("timestamp")
        rolling = subset.set_index("timestamp")["foreignNotional"].rolling(7, min_periods=1).mean()
        ax.plot(rolling.index, rolling.values, label=symbol,
                color=_symbol_color(symbol), linewidth=1.5)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_usd))
    ax.set_xlabel("Date")
    ax.set_ylabel("Daily Volume (USD, 7-day MA)")
    ax.set_title("Daily Trading Volume — BitMEX TradFi Perpetuals")
    ax.legend(loc="upper left")
    plt.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "volume_daily_lines.png"), dpi=150)
    plt.close(fig)
    print("  Saved volume_daily_lines.png")


def plot_market_share_pie(summary):
    """Donut chart of volume market share."""
    fig, ax = plt.subplots(figsize=(10, 8))
    colors = [_symbol_color(sym) for sym in summary.index]
    wedges, texts, autotexts = ax.pie(
        summary["total_notional_usd"],
        labels=summary.index,
        autopct="%1.1f%%",
        colors=colors,
        wedgeprops=dict(width=0.5),
        pctdistance=0.75,
    )
    for t in autotexts:
        t.set_fontsize(9)
    ax.set_title("Volume Market Share — TradFi Perps on BitMEX")
    plt.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "volume_market_share_pie.png"), dpi=150)
    plt.close(fig)
    print("  Saved volume_market_share_pie.png")


def plot_avg_daily_ranking(summary):
    """Horizontal bar chart of average daily turnover, sorted."""
    fig, ax = plt.subplots(figsize=(12, 7))
    s = summary.sort_values("avg_daily_notional_usd")
    colors = [_symbol_color(sym) for sym in s.index]
    bars = ax.barh(s.index, s["avg_daily_notional_usd"], color=colors)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_fmt_usd))
    ax.bar_label(bars, fmt=lambda x: _fmt_usd(x), padding=5)
    ax.set_xlabel("Avg Daily Volume (USD)")
    ax.set_title("Average Daily Volume Ranking — BitMEX TradFi Perps")
    plt.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "volume_avg_daily_ranking.png"), dpi=150)
    plt.close(fig)
    print("  Saved volume_avg_daily_ranking.png")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    client = bitmex(test=False)
    symbols = discover_tradfi_symbols(client)

    # Fetch data for each symbol
    symbol_dfs = {}
    for sym in symbols:
        df = fetch_daily_ohlcv(client, sym)
        if df is not None and not df.empty:
            symbol_dfs[sym] = df

    if not symbol_dfs:
        print("\nNo data fetched for any symbol. Exiting.")
        return

    print(f"\n--- Fetched data for {len(symbol_dfs)} symbols ---")

    # Combine and analyze
    combined = combine_data(symbol_dfs)
    summary = compute_summary(combined)

    summary_path = os.path.join(OUTPUT_DIR, "tradfi_volume_summary.csv")
    summary.to_csv(summary_path)
    print(f"\nSummary saved -> {summary_path}")
    print(summary.to_string())

    # Generate charts
    print("\nGenerating charts...")
    plot_cumulative_bar(summary)
    plot_daily_lines(combined)
    plot_market_share_pie(summary)
    plot_avg_daily_ranking(summary)

    print(f"\nDone! All outputs in {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
