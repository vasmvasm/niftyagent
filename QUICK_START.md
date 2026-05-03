# Quick Start Guide - Dynamic Thematic Indices Fetching

## Installation

```bash
# Navigate to project directory
cd /home/vasmvasm/code/niftyagent

# Set API key
export OPENAI_API_KEY="your_openai_api_key"
```

## How It Works

The dynamic fetching now uses **intelligent multi-level navigation**:

1. **Fetch Main Page**: Gets the thematic indices listing page
2. **Extract Index Links**: Uses LLM to find links to each index page
3. **Navigate to Each Index**: Visits individual index pages
4. **Extract Factsheet URLs**: Uses LLM to find the factsheet PDF on each page
5. **Cache Results**: Saves all factsheet URLs for future use

This approach ensures we get the actual factsheet links from each index's dedicated page.

## Common Usage

### 1. Standard Mode (No Changes to Your Workflow)

```bash
# Same as before - uses hardcoded indices
uv run python nifty_agent.py
```

### 2. Discover New Indices Automatically

```bash
# First run: Fetches from website and caches results
uv run python nifty_agent.py --dynamic

# Subsequent runs: Uses cached data (fast!)
uv run python nifty_agent.py --dynamic
```

### 3. Refresh Cache

```bash
# Clear cache and fetch fresh data
uv run python nifty_agent.py --refresh-cache-only
```

### 4. One-Time Script Usage

```python
from nifty_agent import fetch_thematic_indices_with_llm

# Get latest indices
indices = fetch_thematic_indices_with_llm(use_cache=True)

# Print what was fetched
for name, url in indices.items():
    print(f"{name}: {url}")
```

## What Gets Cached?

```
project_directory/
├── thematic_indices_cache.json    # ← This file gets created on first --dynamic run
├── nifty_agent.py
├── README.md
└── ...
```

## Flag Reference

| Flag | Purpose | Use Case |
|------|---------|----------|
| (none) | Use hardcoded indices | Normal execution, works offline |
| `--dynamic` | Fetch from website + cache | Get latest indices, automatic caching |
| `--fetch-dynamic` | Same as `--dynamic` | Alternative flag |
| `--refresh` | Same as `--dynamic` | Alternative flag |
| `--refresh-cache-only` | Refresh cache only | Update cache without processing |

## Troubleshooting

### "Error extracting data with GPT-4 mini"

Check your API key:
```bash
echo $OPENAI_API_KEY
# Should output your API key, not empty
```

### "Failed to fetch Nifty indices page"

Check internet connection:
```bash
curl https://www.niftyindices.com
# Should return HTML, not error
```

### Cache Issues

Delete the cache file:
```bash
rm thematic_indices_cache.json
```

Then run refresh:
```bash
uv run python nifty_agent.py --refresh-cache-only
```

## Examples

### Example 1: Process all indices with latest data

```bash
# First time - fetches and caches
uv run python nifty_agent.py --dynamic

# Subsequent times - uses cache
uv run python nifty_agent.py --dynamic
```

### Example 2: Programmatically

```python
from nifty_agent import main

# Run with dynamic indices
main(use_dynamic_thematic=True)
```

### Example 3: Get fresh indices every time

```python
from nifty_agent import fetch_thematic_indices_with_llm

# Always fetch fresh (no cache)
indices = fetch_thematic_indices_with_llm(use_cache=False)
```

### Example 4: Monitor the process

```python
import logging
from nifty_agent import main

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Run
main(use_dynamic_thematic=True)
```

## Output

When running with `--dynamic`:

```
================================================================================
REFRESHING THEMATIC INDICES CACHE
================================================================================
✓ Removed old cache: thematic_indices_cache.json
✓ Fetching fresh data from Nifty website...
✓ Successfully fetched 50 indices
✓ Cache saved to: thematic_indices_cache.json

Sample indices:
  1. NIFTY ADITYA BIRLA GROUP
     URL: https://www.niftyindices.com/Factsheet/ind_NIFTY_ADITYA_BIRLA_GROUP.pdf
  2. NIFTY CAPITAL MARKETS
     URL: https://www.niftyindices.com/Factsheet/Factsheet_NiftyCapitalMarkets.pdf
  ...

✓ Dynamic mode enabled: Will fetch thematic indices from Nifty website using LLM
================================================================================
NIFTY INDICES AGENT EXECUTION (SECTORAL & THEMATIC)
================================================================================

--- Processing Sectoral Indices ---

Processing: Nifty Auto... ✓ (success)
Processing: Nifty Bank... ✓ (success)
...

--- Processing Thematic Indices ---

Processing: NIFTY ADITYA BIRLA GROUP... ✓ (success)
Processing: NIFTY CAPITAL MARKETS... ✓ (success)
...

(Results tables and CSV export follow)
```

## Features at a Glance

✨ **Automatic Discovery**: Finds all thematic indices from Nifty website
⚡ **Smart Caching**: Fetches once, uses cached data on subsequent runs
🔄 **Easy Refresh**: Simple flag to refresh cache with latest data
↩️ **Backward Compatible**: Existing workflows continue to work
🛡️ **Error Handling**: Gracefully handles failures and falls back to hardcoded list
📝 **Logging**: Detailed logs for troubleshooting

## Next Steps

- Read [README.md](README.md) for comprehensive documentation
- Check [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) for technical details
- Run `uv run python nifty_agent.py --help` for more options (if implemented)
