# BitMEX TradFi Perpetuals Analysis

Analyze trading volume across traditional finance (TradFi) perpetual futures on [BitMEX](https://www.bitmex.com/) — covering equities like AAPL, TSLA, NVDA, META, AMZN, GOOGL, and MSFT.

All scripts use the **public BitMEX API** — no API keys required.

## Sample Output

### Volume Market Share

![Volume Market Share](output/volume_market_share_pie.png)

### Daily Trading Volume (7-day Moving Average)

![Daily Volume](output/volume_daily_lines.png)

### Total Cumulative Turnover

![Cumulative Turnover](output/volume_cumulative_bar.png)

### Average Daily Volume Ranking

![Avg Daily Ranking](output/volume_avg_daily_ranking.png)

## Key Findings

| Symbol | Total Notional (USD) | Market Share | Avg Daily Volume | Listed Since |
|--------|---------------------|-------------|-----------------|-------------|
| NVDA | $8.8M | 28.4% | $95K/day | Dec 2025 |
| META | $6.4M | 20.8% | $69K/day | Dec 2025 |
| TSLA | $5.6M | 18.0% | $60K/day | Dec 2025 |
| AMZN | $5.4M | 17.4% | $58K/day | Dec 2025 |
| AAPL | $4.5M | 14.6% | $49K/day | Dec 2025 |
| GOOGL | $186K | 0.6% | $27K/day | Mar 2026 |
| MSFT | $62K | 0.2% | $9K/day | Mar 2026 |

> Data as of March 2026. NVDA dominates with ~28% of all TradFi perp volume on BitMEX.

## Project Structure

```
.
├── fetch_aapl.py                        # Fetch OHLCV data for a single symbol
├── requirements.txt                     # Python dependencies
├── scripts/
│   ├── tradfi_volume_compare.py         # Multi-symbol volume comparison & charts
│   ├── fetch_funding.py                 # Fetch perpetual funding rate history
│   ├── fetch_quotes.py                  # Fetch L1 orderbook snapshots (bid/ask)
│   └── create_notebook.py               # Generate Jupyter analysis notebook
├── data/
│   └── raw/                             # Downloaded CSV data per symbol
│       ├── AAPLUSDT_1d.csv
│       ├── NVDAUSDT_1d.csv
│       └── ...
└── output/
    ├── tradfi_volume_summary.csv        # Summary statistics per symbol
    ├── volume_cumulative_bar.png        # Total turnover bar chart
    ├── volume_daily_lines.png           # Daily volume time series
    ├── volume_market_share_pie.png      # Market share donut chart
    └── volume_avg_daily_ranking.png     # Avg daily volume ranking
```

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the volume comparison

```bash
python scripts/tradfi_volume_compare.py
```

This will:
1. Auto-discover all active TradFi USDT perpetuals on BitMEX
2. Fetch all historical daily OHLCV data for each symbol
3. Save raw CSVs to `data/raw/`
4. Generate 4 comparison charts + summary CSV in `output/`

### 3. Fetch data for a single symbol

```bash
python fetch_aapl.py
```

Fetches hourly candles for AAPLUSDT by default. Edit the `symbol_to_fetch` and `bin_size` variables at the bottom of the file to customize.

## Additional Scripts

### Funding Rate History

```bash
python scripts/fetch_funding.py
```

Fetches historical funding rates for AAPLUSDT. Useful for understanding the cost of holding perpetual positions.

### Orderbook Snapshots (L1 Quotes)

```bash
python scripts/fetch_quotes.py
```

Fetches bid/ask snapshots for the last 24 hours. Use this to analyze spreads and liquidity.

### Generate Analysis Notebook

```bash
python scripts/create_notebook.py
```

Creates a Jupyter notebook (`notebooks/analysis.ipynb`) with spread analysis and funding rate visualizations.

## API Reference

All scripts use the [`bitmex`](https://pypi.org/project/bitmex/) Python package, which wraps the [BitMEX REST API](https://www.bitmex.com/api/explorer/).

**Public endpoints used (no authentication required):**

| Endpoint | Description | Used By |
|----------|-------------|---------|
| `Trade.Trade_getBucketed` | OHLCV candle data (1m, 5m, 1h, 1d) | `fetch_aapl.py`, `tradfi_volume_compare.py` |
| `Instrument.Instrument_getActive` | List all active instruments | `tradfi_volume_compare.py` |
| `Funding.Funding_get` | Historical funding rates | `fetch_funding.py` |
| `Quote.Quote_get` | L1 orderbook snapshots | `fetch_quotes.py` |

**Rate limits:** All scripts include a 1.2-second sleep between API calls to stay within BitMEX rate limits.

### Key API Learnings

BitMEX's public API supports TradFi (traditional finance) perpetual futures alongside crypto, accessible without authentication via the `bitmex` pip package wrapper. The API uses pagination with a 750-item batch limit and requires respectful rate limiting (~1.2s between calls). **Critical discovery:** the `foreignNotional` field represents actual USD notional volume, while `turnover` is in raw satoshi-like units and shouldn't be used for dollar comparisons. The `Trade_getBucketed`, `Instrument_getActive`, `Funding_get`, and `Quote_get` endpoints provide OHLCV candles, instrument metadata, funding rates, and orderbook snapshots respectively. Dynamic symbol discovery via the Instrument endpoint makes it easy to find newly listed TradFi perps without hardcoding.

## TradFi Perpetual Symbols

BitMEX equity perpetuals use the naming convention `{TICKER}USDT`:

| Symbol | Underlying |
|--------|-----------|
| `AAPLUSDT` | Apple Inc. |
| `TSLAUSDT` | Tesla Inc. |
| `NVDAUSDT` | NVIDIA Corp. |
| `METAUSDT` | Meta Platforms |
| `AMZNUSDT` | Amazon.com |
| `GOOGLUSDT` | Alphabet Inc. |
| `MSFTUSDT` | Microsoft Corp. |

New symbols are auto-discovered by `tradfi_volume_compare.py` via the Instrument endpoint.

## Requirements

- Python 3.7+
- No API keys needed (public endpoints only)
- See [requirements.txt](requirements.txt) for package dependencies

## License

MIT
