# Nifty Agent - LangGraph PDF Downloader

A LangGraph-based agent that downloads PDF factsheets from Nifty Indices website and extracts structured data including returns, holdings, and sector representation (for thematic indices).

## Features

- **PDF Download**: Downloads PDF factsheets from Nifty Indices with proper error handling
- **Data Extraction**: Extracts key metrics using GPT-4o mini:
  - Number of constituents
  - Launch date
  - 1-year and 5-year returns
  - 5-year standard deviation
  - Top 3 holdings with weightages
  - **Top 3 sector representation (for thematic indices)** ✨
- **Organized Output**: 
  - Tabular display of returns & performance
  - Top 3 holdings by sector
  - **Sector representation table for thematic indices** ✨
  - Combined CSV export with all data
- **Robust Error Handling**: Comprehensive logging and error management
- **State Management**: Uses LangGraph's state management for workflow control

## Installation

This project uses [uv](https://docs.astral.sh/uv/) for dependency management.

1. Make sure you have uv installed:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. The dependencies are already configured in `pyproject.toml` and will be automatically installed when you run the agent.

## Usage

### Basic Usage

Run the agent to process all configured indices:

```bash
uv run python nifty_agent.py
```

This will:
1. Download and process all sectoral indices configured in `sectoral_indices_factsheets`
2. Download and process all thematic indices (from hardcoded list by default)
3. Generate comprehensive tables and a combined CSV file with extracted data

### Dynamic Fetching of Thematic Indices

To automatically discover and fetch thematic indices from the Nifty website using LLM:

```bash
uv run python nifty_agent.py --dynamic
```

This will:
1. Use LLM to extract all thematic indices from https://www.niftyindices.com/indices/equity/thematic-indices
2. Cache the results in `thematic_indices_cache.json` for future use
3. Process all discovered indices automatically

**Alternative flags**: `--fetch-dynamic` or `--refresh` work the same way.

### Dynamic Fetching - Usage in Code

```python
from nifty_agent import fetch_thematic_indices_with_llm, get_thematic_indices_factsheets

# Option 1: Fetch directly
thematic_indices = fetch_thematic_indices_with_llm(use_cache=True)

# Option 2: Use the wrapper function
thematic_indices = get_thematic_indices_factsheets(use_dynamic=True, use_cache=True)

# Option 3: Run main with dynamic flag
main(use_dynamic_thematic=True)
```

### Programmatic Usage

```python
from agent import NiftyAgent

# Create agent instance
agent = NiftyAgent()

# Download and extract data from a thematic index
result = agent.run(
    "https://www.niftyindices.com/Factsheet/ind_NIFTY_ADITYA_BIRLA_GROUP.pdf",
    download_enabled=True,
    index_name="NIFTY ADITYA BIRLA GROUP"
)

# Check results
if result['status'] == 'success':
    returns_data = result.get('returns_data', {})
    holdings_data = result.get('holdings_data', {})
    sector_data = result.get('sector_representation_data', {})
    
    print(f"Returns: {returns_data}")
    print(f"Top Holdings: {holdings_data.get('top_holdings')}")
    print(f"Sector Representation: {sector_data.get('sector_representation')}")
else:
    print(f"Error: {result.get('error')}")
```

## Thematic Indices - Sector Representation

For thematic indices, the agent now extracts and displays **top 3 sector representation with their weights**:

### Output Example

The combined table includes a "Top 3 Sector Representation" column for thematic indices:

```
Index Type | Sector | No. of Constituents | ... | Top 3 Holdings | Top 3 Sector Representation
-----------|--------|---------------------|-----|----------------|----------------------------
Thematic   | NIFTY ADITYA... | 10 | ... | 1: Company A (15.5%) | 1: Financial Services (35.2%)
           |        |                 |     | 2: Company B (12.3%) | 2: Industrial (25.8%)
           |        |                 |     | 3: Company C (10.1%) | 3: Energy (18.5%)
```

## Agent Workflow

The agent follows this workflow for each index:

1. **Router Node**: Determines processing path based on download flag
2. **PDF Download**: Downloads factsheet from the provided URL
3. **Text Extraction**: Extracts all text and tables from PDF
4. **Data Extraction**: Uses GPT-4o mini to extract:
   - Returns metrics (1Y, 5Y, Std Dev)
   - Top 3 holdings with weightages
   - Top 3 sector representation (for thematic indices)
5. **Data Collection**: Aggregates results from all indices
6. **Report Generation**:
   - Returns & Performance Summary table
   - Top 3 Holdings table
   - Sector Representation table (thematic indices only)
   - Combined CSV export

## Architecture

The agent is built using LangGraph with a modular architecture:

### File Structure

```
niftyagent/
├── __init__.py                      # Package initialization
├── state.py                         # AgentState type definition (includes sector_representation_data)
├── nodes.py                         # Workflow nodes with sector extraction
├── agent.py                         # NiftyAgent main class
├── nifty_agent.py                   # Entry point script with data collection & export
├── nifty_sectoral_combined.csv      # Output: Combined data with holdings & sectors
├── pyproject.toml                   # Project dependencies
└── README.md                        # Documentation
```

### Components

- **state.py**: Contains `AgentState` TypedDict defining the agent's state including:
  - `returns_data`: Performance metrics
  - `holdings_data`: Top 3 company holdings
  - `sector_representation_data`: Top 3 sectors with weights ✨
  
- **nodes.py**: Workflow nodes including:
  - `router_node`: Routes based on download flag
  - `download_pdf_node`: Downloads PDF from URL
  - `extract_text_node`: Extracts text from PDF
  - `extract_returns_node`: Uses GPT-4o mini to extract all data including sectors ✨
  - `should_download_by_flag`: Conditional edge for routing
  
- **agent.py**: `NiftyAgent` main class orchestrating the workflow
- **nifty_agent.py**: Entry point that processes indices and exports results

## Output Files

### Console Output

The script prints three main tables:

1. **RETURNS & PERFORMANCE SUMMARY**: Shows key metrics for all indices
2. **TOP 3 CONTRIBUTORS (HOLDINGS) BY SECTOR**: Shows top holdings for each sector
3. **SECTOR REPRESENTATION FOR THEMATIC INDICES**: Shows top sectors for thematic indices ✨
4. **COMBINED VIEW**: Comprehensive table with all metrics and top holdings

### CSV Export

**File**: `nifty_sectoral_combined.csv`

Columns:
- Index Type (Sectoral/Thematic)
- Sector/Index Name
- No. of Constituents
- Launch Date
- 1 Year Return (%)
- 5 Year Return (%)
- 5 Year Std Dev (%)
- Top 3 Holdings (Company name and weight)
- **Top 3 Sector Representation** (Sector name and weight) ✨

For sectoral indices, the "Top 3 Sector Representation" column is empty or omitted.

## Configuration

Edit the dictionaries in `nifty_agent.py` to configure which indices to process:

```python
sectoral_indices_factsheets = {
    "Nifty Auto": "https://www.niftyindices.com/Factsheet/ind_nifty_auto.pdf",
    "Nifty Bank": "https://www.niftyindices.com/Factsheet/ind_nifty_bank.pdf"
}

thematic_indices_factsheets = {
    "NIFTY ADITYA BIRLA GROUP": "https://www.niftyindices.com/Factsheet/ind_NIFTY_ADITYA_BIRLA_GROUP.pdf",
    "NIFTY CAPITAL MARKETS": "https://www.niftyindices.com/Factsheet/Factsheet_NiftyCapitalMarkets.pdf"
}
```

### Dynamic Fetching Configuration

When using `--dynamic` flag, the agent will:

1. **Fetch** the Nifty thematic indices page
2. **Extract** index names and factsheet URLs using LLM
3. **Cache** results in `thematic_indices_cache.json`
4. **Reuse** cached data on subsequent runs (use `--refresh` to force refetch)

#### Cache File Format

**File**: `thematic_indices_cache.json`

```json
{
  "NIFTY ADITYA BIRLA GROUP": "https://www.niftyindices.com/Factsheet/ind_NIFTY_ADITYA_BIRLA_GROUP.pdf",
  "NIFTY CAPITAL MARKETS": "https://www.niftyindices.com/Factsheet/Factsheet_NiftyCapitalMarkets.pdf",
  ...
}
```

To clear cache and force refetch, delete the `thematic_indices_cache.json` file or use `--refresh` flag.

### LLM Configuration

The dynamic fetching uses **GPT-4o mini** for extraction. Make sure you have:

```bash
export OPENAI_API_KEY="your_api_key_here"
```

Or add it to your `.env` file:

```
OPENAI_API_KEY=your_api_key_here
```

## Error Handling

The agent handles various error scenarios:
- Network connectivity issues
- Invalid URLs
- HTTP errors
- File system errors
- Timeout errors
- PDF extraction failures
- Invalid JSON responses from LLM

All errors are logged and returned in the agent state for proper error reporting.

## Dependencies

Key dependencies include:
- `langchain-openai`: GPT-4o mini for data extraction
- `pdfplumber`: PDF text extraction
- `PyPDF2`: Fallback PDF reading
- `requests`: HTTP client for downloads
- `python-dotenv`: Environment variable management
- `tabulate`: Table formatting for console output

See `pyproject.toml` for the complete dependency list.

## Command-Line Usage Examples

### Standard Mode (Hardcoded Indices)

```bash
# Process all sectoral and thematic indices (uses hardcoded list)
uv run python nifty_agent.py
```

### Dynamic Mode (Fetch from Website)

```bash
# Fetch thematic indices from Nifty website and process all
uv run python nifty_agent.py --dynamic

# Alternative flags do the same:
uv run python nifty_agent.py --fetch-dynamic
uv run python nifty_agent.py --refresh
```

### Cache Management

```bash
# Refresh cache by deleting old file and fetching fresh data
uv run python nifty_agent.py --refresh-cache-only

# Or manually clear cache
rm thematic_indices_cache.json
```

## Functions Reference

### Main Functions

#### `fetch_thematic_indices_with_llm(use_cache=True, cache_file="thematic_indices_cache.json")`

Automatically discovers thematic indices from Nifty website using LLM.

**Parameters:**
- `use_cache` (bool): If True, use cached data if available
- `cache_file` (str): Path to cache file

**Returns:** Dictionary mapping index names to factsheet URLs

**Example:**
```python
indices = fetch_thematic_indices_with_llm(use_cache=True)
for name, url in indices.items():
    print(f"{name}: {url}")
```

#### `get_thematic_indices_factsheets(use_dynamic=False, use_cache=True)`

Wrapper function to get thematic indices (dynamic or hardcoded).

**Parameters:**
- `use_dynamic` (bool): If True, fetch dynamically; if False, use hardcoded list
- `use_cache` (bool): If True (and use_dynamic=True), use cached data

**Returns:** Dictionary of thematic indices

**Example:**
```python
# Get dynamic indices
indices = get_thematic_indices_factsheets(use_dynamic=True, use_cache=True)

# Get hardcoded indices
indices = get_thematic_indices_factsheets(use_dynamic=False)
```

#### `main(use_dynamic_thematic=False)`

Main execution function to process all indices.

**Parameters:**
- `use_dynamic_thematic` (bool): If True, fetch thematic indices dynamically

**Example:**
```python
from nifty_agent import main

# Process with dynamic thematic indices
main(use_dynamic_thematic=True)

# Process with hardcoded indices
main(use_dynamic_thematic=False)
```

### Agent Class

#### `NiftyAgent.run(pdf_url, download_enabled, index_name="")`

Run the agent for a single index.

**Parameters:**
- `pdf_url` (str): URL to the PDF factsheet
- `download_enabled` (bool): Whether to download the PDF
- `index_name` (str): Name of the index (for file naming)

**Returns:** Dictionary with extracted data and status

**Example:**
```python
from agent import NiftyAgent

agent = NiftyAgent()
result = agent.run(
    "https://www.niftyindices.com/Factsheet/ind_NIFTY_ADITYA_BIRLA_GROUP.pdf",
    download_enabled=True,
    index_name="NIFTY ADITYA BIRLA GROUP"
)

if result['status'] == 'success':
    print(result['returns_data'])
    print(result['holdings_data'])
```

## Troubleshooting

### LLM Extraction Fails

**Issue:** "Error extracting data with GPT-4 mini"

**Solution:**
1. Check OPENAI_API_KEY is set: `echo $OPENAI_API_KEY`
2. Verify API key is valid
3. Check OpenAI account has credits
4. Review API rate limits

### Dynamic Fetch Fails

**Issue:** "Failed to fetch Nifty indices page"

**Solution:**
1. Check internet connection
2. Verify Nifty website is accessible: `curl https://www.niftyindices.com`
3. The website might have changed structure - you may need to update the extraction prompt
4. Fall back to hardcoded list: remove `--dynamic` flag

### Cache Issues

**Issue:** Stale or corrupted cache

**Solution:**
```bash
# Delete cache file
rm thematic_indices_cache.json

# Run with refresh flag
uv run python nifty_agent.py --refresh-cache-only
```

## Advanced Usage

### Batch Processing with Custom Indices

```python
from agent import NiftyAgent
from nifty_agent import fetch_thematic_indices_with_llm
import logging

logging.basicConfig(level=logging.INFO)

# Get fresh indices
custom_indices = fetch_thematic_indices_with_llm(use_cache=False)

# Process specific indices
for index_name, pdf_url in list(custom_indices.items())[:5]:  # First 5
    agent = NiftyAgent()
    result = agent.run(pdf_url, download_enabled=True, index_name=index_name)
    
    if result['status'] == 'success':
        print(f"✓ {index_name}")
    else:
        print(f"✗ {index_name}: {result.get('error')}")
```

### Monitoring and Logging

The script uses Python's `logging` module. To capture all logs:

```python
import logging

# Set detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from nifty_agent import main
main(use_dynamic_thematic=True)
```
