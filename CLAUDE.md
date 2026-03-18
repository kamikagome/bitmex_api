# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**bitmex_api** is a Python project for fetching and analyzing trading data from BitMEX's TradFi (traditional finance) perpetual futures. It focuses on equity perps like AAPL, TSLA, NVDA, META, AMZN, GOOGL, and MSFT using the public BitMEX API (no authentication required).

## Architecture

### Entry Points

- **`fetch_aapl.py`** — Single-symbol OHLCV data fetcher. Uses paginated `Trade.Trade_getBucketed` calls with configurable symbol and bin size (`1m`, `5m`, `1h`, `1d`). Outputs CSV.

- **`scripts/tradfi_volume_compare.py`** — Multi-symbol volume comparison pipeline:
  1. `discover_tradfi_symbols()` — queries `Instrument.Instrument_getActive()`, filters for USDT-settled TradFi perps by `rootSymbol`
  2. `fetch_daily_ohlcv()` — paginated daily data fetch per symbol (adapted from `fetch_aapl.py`)
  3. `combine_data()` / `compute_summary()` — aggregation and statistics
  4. Four `plot_*()` functions — generate matplotlib charts to `output/`

- **`scripts/fetch_funding.py`** — Fetches historical funding rates via `Funding.Funding_get`
- **`scripts/fetch_quotes.py`** — Fetches L1 orderbook snapshots via `Quote.Quote_get`
- **`scripts/create_notebook.py`** — Generates a Jupyter notebook for spread/funding analysis

### Key Design Patterns

- **Public API only**: All scripts use `bitmex(test=False)` with no API keys. Only public endpoints are called.
- **Pagination**: `fetch_aapl.py` and `tradfi_volume_compare.py` paginate by calculating time offsets. Batch size is 750 (BitMEX max). Each request sleeps 1.2s to respect rate limits.
- **Symbol discovery**: `tradfi_volume_compare.py` dynamically discovers TradFi symbols via the Instrument endpoint, with a hardcoded fallback list.
- **USD values**: Use `foreignNotional` (not `turnover`) for dollar-denominated comparisons. The `turnover` field is in raw units (not USD).

### Data Flow

```
BitMEX API → fetch scripts → data/raw/*.csv → analysis/charting → output/*.png + output/*.csv
```

## Common Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run full volume comparison (fetches data + generates charts)
python scripts/tradfi_volume_compare.py

# Fetch single-symbol OHLCV data
python fetch_aapl.py

# Fetch funding rates
python scripts/fetch_funding.py

# Fetch orderbook quotes
python scripts/fetch_quotes.py

# Generate analysis notebook
python scripts/create_notebook.py
```

## Important Notes

- **No tests**: This project has no test suite. Verify by running scripts and inspecting CSV/chart output.
- **Rate limiting**: All API calls include `time.sleep(1.2)` between requests. Do not reduce this or you will hit HTTP 429 errors.
- **Bin sizes**: Valid values are `1m`, `5m`, `1h`, `1d`. Minute-level data takes significantly longer to download.
- **Symbol naming**: BitMEX TradFi perps follow `{TICKER}USDT` convention (e.g., `AAPLUSDT`, `NVDAUSDT`).
- **Output directories**: `data/raw/` and `output/` are created automatically by scripts via `os.makedirs(exist_ok=True)`.
- **Dependencies**: The `bitmex` pip package is the official BitMEX REST wrapper. It uses Swagger/Bravado under the hood.

## Git Workflow

- Create a feature branch (`feature_<name>`) before making changes
- Commit on the feature branch, not directly on `main`
