#!/usr/bin/env python3
"""
LangGraph Agent for downloading Nifty Auto PDF factsheet
"""

import os
import logging
import re
import requests
import json
from dotenv import load_dotenv
from agent import NiftyAgent

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_index_links_with_regex(html_content: str) -> dict:
    """
    Extract thematic index names and their page links using pure regex.
    
    Args:
        html_content: HTML content from the main thematic indices page
    
    Returns:
        Dictionary mapping index names to their page URLs
    """
    indices = {}
    
    # Look for links with pattern: href="/indices/equity/thematic-indices/..." with preceding text
    # Pattern: <a href="/indices/equity/thematic-indices/...">Index Name</a>
    pattern = r'<a\s+href=["\'](https?://[^"\']*|/[^"\']*thematic-indices/[^"\']*)["\'](?:[^>]*)>([^<]+)</a>'
    
    matches = re.finditer(pattern, html_content, re.IGNORECASE)
    
    for match in matches:
        url = match.group(1)
        text = match.group(2).strip()
        
        # Only include if it looks like an index name (not navigation elements)
        if text and len(text) > 2 and not any(nav_word in text.lower() for nav_word in ['home', 'back', 'next', 'previous']):
            # Convert relative URLs to absolute
            if not url.startswith('http'):
                if url.startswith('/'):
                    url = f"https://www.niftyindices.com{url}"
                else:
                    url = f"https://www.niftyindices.com/{url}"
            
            indices[text] = url
    
    logger.info(f"Regex extraction found {len(indices)} index links")
    return indices


def extract_factsheet_url_with_regex(html_content: str) -> str:
    """
    Extract factsheet PDF URL from an index page using pure regex.
    
    Args:
        html_content: HTML content from an individual index page
    
    Returns:
        Absolute URL to the factsheet PDF, or empty string if not found
    """
    
    # Pattern 1: Direct href with "Factsheet" and ".pdf"
    # Matches: href="/Factsheet/ind_nifty_auto.pdf"
    #          href="../../../Factsheet/ind_nifty_auto.pdf"
    #          href="Factsheet/ind_nifty_auto.pdf"
    pattern1 = r'href=["\']((?:[\.\/]*)*[^"\']*Factsheet[^"\']*\.pdf[^"\']*)["\']'
    
    match = re.search(pattern1, html_content, re.IGNORECASE)
    
    if match:
        pdf_url = match.group(1)
        
        # Convert to absolute URL if needed
        if not pdf_url.startswith('http'):
            # Remove leading dots and slashes for relative paths
            if pdf_url.startswith('..'):
                # Handle paths like ../../../Factsheet/ind_nifty_auto.pdf
                pdf_url = re.sub(r'^\.{2}(?:/\.{2})*/', '', pdf_url)
            
            pdf_url = pdf_url.lstrip('./')
            
            if pdf_url.startswith('/'):
                pdf_url = f"https://www.niftyindices.com{pdf_url}"
            else:
                pdf_url = f"https://www.niftyindices.com/{pdf_url}"
        
        logger.info(f"Regex extraction found factsheet: {pdf_url}")
        return pdf_url
    
    logger.warning("Factsheet PDF URL not found using regex")
    return ""


def fetch_thematic_indices_with_regex(use_cache=True, cache_file="thematic_indices_cache.json") -> dict:
    """
    Automatically discover and extract thematic indices and their factsheet URLs from Nifty website using pure regex.
    
    This function:
    1. Fetches the main thematic indices page
    2. Uses regex to extract index names and their page links
    3. Navigates to each index page
    4. Uses regex to extract the factsheet URL from each page
    
    Args:
        use_cache: If True, use cached data if available to avoid repeated API calls
        cache_file: Path to cache file for storing fetched indices
    
    Returns:
        Dictionary mapping index names to factsheet URLs
    """
    
    # Check cache first
    if use_cache and os.path.exists(cache_file):
        try:
            logger.info(f"Loading thematic indices from cache: {cache_file}")
            with open(cache_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load cache: {str(e)}, fetching fresh data")
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        logger.info("Fetching main thematic indices page from Nifty website...")
        
        # Step 1: Fetch the main thematic indices page
        response = requests.get(
            "https://www.niftyindices.com/indices/equity/thematic-indices",
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        
        main_page_html = response.text
        logger.info(f"Successfully fetched main page ({len(main_page_html)} characters)")
        
        # Step 2: Use regex to extract index names and their page links from main page
        logger.info("Using regex to extract index page links from main page...")
        
        index_pages = extract_index_links_with_regex(main_page_html)
        logger.info(f"Found {len(index_pages)} index page links")
        
        # Step 3: Navigate to each index page and extract factsheet URL
        logger.info("Navigating to each index page to fetch factsheet URLs...")
        
        thematic_indices = {}
        failed_indices = []
        
        for idx_num, (index_name, index_page_url) in enumerate(index_pages.items(), 1):
            try:
                logger.info(f"[{idx_num}/{len(index_pages)}] Fetching factsheet for: {index_page_url}")
                
                # Ensure URL is absolute
                if not index_page_url.startswith('http'):
                    if index_page_url.startswith('/'):
                        index_page_url = f"https://www.niftyindices.com{index_page_url}"
                    else:
                        index_page_url = f"https://www.niftyindices.com/{index_page_url}"
                
                # Fetch the individual index page
                page_response = requests.get(index_page_url, headers=headers, timeout=30)
                page_response.raise_for_status()
                
                index_page_html = page_response.text
                
                # Step 4: Use regex to extract factsheet URL from this page
                factsheet_url = extract_factsheet_url_with_regex(index_page_html)
                
                if factsheet_url:
                    thematic_indices[index_name] = factsheet_url
                    logger.info(f"  ✓ Found factsheet: {factsheet_url}")
                else:
                    logger.warning(f"  ⚠ Factsheet not found on page")
                    failed_indices.append((index_name, "Factsheet URL not found"))
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"  ✗ Network error fetching {index_name} page: {str(e)}")
                failed_indices.append((index_name, f"Network error: {str(e)}"))
            except Exception as e:
                logger.error(f"  ✗ Error processing {index_name}: {str(e)}")
                failed_indices.append((index_name, str(e)))
        
        logger.info(f"Successfully extracted {len(thematic_indices)} factsheet URLs")
        if failed_indices:
            logger.warning(f"Failed to extract {len(failed_indices)} indices:")
            for name, reason in failed_indices:
                logger.warning(f"  - {name}: {reason}")
        
        # Cache the results
        if use_cache and thematic_indices:
            try:
                with open(cache_file, 'w') as f:
                    json.dump(thematic_indices, f, indent=2)
                logger.info(f"Cached {len(thematic_indices)} indices to: {cache_file}")
            except Exception as e:
                logger.warning(f"Could not cache results: {str(e)}")
        
        return thematic_indices
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch Nifty indices page: {str(e)}")
        return {}
    except Exception as e:
        logger.error(f"Error extracting thematic indices: {str(e)}")
        return {}


def get_thematic_indices_factsheets(use_dynamic=False, use_cache=True) -> dict:
    """
    Get thematic indices factsheet URLs.
    
    Args:
        use_dynamic: If True, dynamically fetch indices from Nifty website using regex.
                    If False, use the hardcoded list.
        use_cache: If True (and use_dynamic=True), use cached data to avoid repeated API calls
    
    Returns:
        Dictionary mapping index names to factsheet URLs
    """
    if use_dynamic:
        logger.info("Fetching thematic indices dynamically...")
        dynamic_indices = fetch_thematic_indices_with_regex(use_cache=use_cache)
        if dynamic_indices:
            return dynamic_indices
        else:
            logger.warning("Dynamic fetch failed, falling back to hardcoded list")
    
    # Hardcoded fallback list
    return {}


sectoral_indices_factsheets = {
    "Nifty Auto": "https://www.niftyindices.com/Factsheet/ind_nifty_auto.pdf",
    "Nifty Bank": "https://www.niftyindices.com/Factsheet/ind_nifty_bank.pdf",
    "Nifty Chemicals": "https://www.niftyindices.com/Factsheet/Factsheet_Nifty_Chemicals.pdf",
    "Nifty Financial Services": "https://www.niftyindices.com/Factsheet/ind_Nifty_Financial_Services.pdf",
    "Nifty Financial Services 25/50": "https://www.niftyindices.com/Factsheet/Factsheet_Nifty_FinServ_25_50.pdf",
    "Nifty Financial Services Ex-Bank": "https://www.niftyindices.com/Factsheet/Factsheet_NiftyFinancialServicesExBank.pdf",
    "Nifty FMCG": "https://www.niftyindices.com/Factsheet/ind_nifty_FMCG.pdf",
    "Nifty Healthcare": "https://www.niftyindices.com/Factsheet/Factsheet_Nifty_Healthcare_Index.pdf",
    "Nifty IT": "https://www.niftyindices.com/Factsheet/ind_nifty_it.pdf",
    "Nifty Media": "https://www.niftyindices.com/Factsheet/ind_nifty_media.pdf",
    "Nifty Metal": "https://www.niftyindices.com/Factsheet/ind_nifty_metal.pdf",
    "Nifty Pharma": "https://www.niftyindices.com/Factsheet/ind_nifty_pharma.pdf",
    "Nifty Private Bank": "https://www.niftyindices.com/Factsheet/ind_nifty_private_bank.pdf",
    "Nifty PSU Bank": "https://www.niftyindices.com/Factsheet/ind_nifty_psu_bank.pdf",
    "Nifty Realty": "https://www.niftyindices.com/Factsheet/ind_nifty_realty.pdf",
    "Nifty Consumer Durables": "https://www.niftyindices.com/Factsheet/Factsheet_nifty_consumer_durables.pdf",
    "Nifty Oil & Gas": "https://www.niftyindices.com/Factsheet/Factsheet_nifty_oil_and_gas.pdf",
    "Nifty500 Healthcare": "https://www.niftyindices.com/Factsheet/Factsheet_Nifty500HealthCare.pdf",
    "Nifty MidSmall Healthcare": "https://www.niftyindices.com/Factsheet/Factsheet_NiftyMidSmallHealthCare.pdf",
    "Nifty MidSmall Financial Services": "https://www.niftyindices.com/Factsheet/Factsheet_NiftyMidSmallFinancialSevices.pdf",
    "Nifty MidSmall IT & Telecom": "https://www.niftyindices.com/Factsheet/Factsheet_NiftyMidSmallITAndTelecom.pdf"
}


def main(use_dynamic_thematic=False, download_enabled=True):
    """Main function to run the agent for all sectoral and thematic indices and collect results in a table
    
    Args:
        use_dynamic_thematic: If True, dynamically fetch thematic indices from Nifty website using regex.
                             If False, use the hardcoded list.
        download_enabled: If True, enable downloading of factsheets.
    """
    # Load environment variables
    load_dotenv()
    
    from tabulate import tabulate
    import csv
    
    # Store results for each indexi
    results = []
    holdings_results = []
    sector_results = []
    
    print("\n" + "="*80)
    print("NIFTY INDICES AGENT EXECUTION (SECTORAL & THEMATIC)")
    print("="*80)
    
    # Get thematic indices (dynamically or from cache/hardcoded)
    thematic_indices_to_use = get_thematic_indices_factsheets(use_dynamic=use_dynamic_thematic, use_cache=True)
    
    # Combine all indices to process
    all_indices = []
    
    # Add sectoral indices
    for index_name, factsheet_url in sectoral_indices_factsheets.items():
        all_indices.append(("Sectoral", index_name, factsheet_url))
    
    # Add thematic indices
    for index_name, factsheet_url in thematic_indices_to_use.items():
        all_indices.append(("Thematic", index_name, factsheet_url))
    
    # Process each index
    for index_type, index_name, factsheet_url in all_indices:
        print(f"\n➤ Processing {index_type} Index: {index_name}")
        
        try:
            agent = NiftyAgent()
            result = agent.run(factsheet_url, download_enabled=download_enabled)

            print(result)
            if result.get('status') == 'success':
                returns_data = result.get('returns_data', {})
                holdings_data = result.get('holdings_data', {})
                sector_representation_data = result.get('sector_representation_data', {})
                
                # Log extraction statistics
                logger.info(f"✓ Successfully extracted stats for {index_name}")
                
                # Log returns data extraction
                if returns_data:
                    constituents = returns_data.get('no_of_constituents', 'N/A')
                    launch_date = returns_data.get('launch_date', 'N/A')
                    one_year = returns_data.get('one_year_return', 'N/A')
                    five_year = returns_data.get('five_year_return', 'N/A')
                    std_dev = returns_data.get('five_year_std_dev', 'N/A')
                    beta = returns_data.get('five_year_beta_nifty50', 'N/A')
                    correlation = returns_data.get('five_year_correlation_nifty50', 'N/A')
                    logger.info(f"  ├─ Returns Data: constituents={constituents}, launch_date={launch_date}, 1Y={one_year}, 5Y={five_year}, StdDev={std_dev}, Beta (5Y)={beta}, Correlation (5Y)={correlation}")
                
                # Log holdings data extraction
                top_holdings = holdings_data.get('top_holdings', [])
                if top_holdings:
                    logger.info(f"  ├─ Holdings: Extracted {len(top_holdings)} top holdings")
                    for idx, holding in enumerate(top_holdings, 1):
                        company = holding.get('company_name', 'N/A')
                        weight = holding.get('weightage', 'N/A')
                        logger.debug(f"      └─ {idx}. {company} ({weight})")
                
                # Log sector representation extraction (for thematic indices)
                if index_type == "Thematic":
                    sector_rep = sector_representation_data.get('sector_representation', [])
                    if sector_rep:
                        logger.info(f"  └─ Sector Representation: Extracted {len(sector_rep)} sectors")
                        for idx, sector in enumerate(sector_rep, 1):
                            sector_name = sector.get('sector_name', 'N/A')
                            weight = sector.get('weight', 'N/A')
                            logger.debug(f"      └─ {idx}. {sector_name} ({weight})")
                
                # Collect results for the table
                results.append({
                    'Index Type': index_type,
                    'Index Name': index_name,
                    'No. of Constituents': returns_data.get('no_of_constituents', 'N/A'),
                    'Launch Date': returns_data.get('launch_date', 'N/A'),
                    '1 Year Return': returns_data.get('one_year_return', 'N/A'),
                    '5 Year Return': returns_data.get('five_year_return', 'N/A'),
                    '5 Year Std Dev': returns_data.get('five_year_std_dev', 'N/A'),
                    'Beta (NIFTY 50)': returns_data.get('five_year_beta_nifty50', 'N/A'),
                    'Correlation (NIFTY 50)': returns_data.get('five_year_correlation_nifty50', 'N/A')
                })
                
                # Collect top holdings
                for idx, holding in enumerate(top_holdings, 1):
                    holdings_results.append({
                        'Index Type': index_type,
                        'Sector': index_name,
                        'Rank': idx,
                        'Company': holding.get('company_name', 'N/A'),
                        'Weightage': holding.get('weightage', 'N/A')
                    })
                
                # Collect sector representation (for thematic indices)
                if index_type == "Thematic":
                    sector_rep = sector_representation_data.get('sector_representation', [])
                    for idx, sector in enumerate(sector_rep, 1):
                        sector_results.append({
                            'Index Type': index_type,
                            'Index Name': index_name,
                            'Rank': idx,
                            'Sector': sector.get('sector_name', 'N/A'),
                            'Weight': sector.get('weight', 'N/A')
                        })
                
                print(f"✓ ({result.get('status', 'Unknown')})")
        
        except Exception as e:
            print(f"✗ SKIPPED (Exception: {str(e)[:100]})")
            logger.error(f"Error processing index '{index_name}': {str(e)}")
            continue
    
    # Log overall extraction summary
    logger.info("="*80)
    logger.info("EXTRACTION SUMMARY")
    logger.info("="*80)
    logger.info(f"Total indices processed: {len(all_indices)}")
    logger.info(f"Successfully extracted returns data: {len(results)}")
    logger.info(f"Successfully extracted holdings: {len(holdings_results)} (from {len(set(h['Sector'] for h in holdings_results))} indices)")
    logger.info(f"Successfully extracted sector representation: {len(sector_results)} (from {len(set(s['Index Name'] for s in sector_results))} thematic indices)")
    logger.info("="*80)
    
    # Print results in tabular form
    print("\n" + "="*80)
    print("RETURNS & PERFORMANCE SUMMARY")
    print("="*80)
    print(tabulate(results, headers="keys", tablefmt="grid"))
    
    # Print holdings in tabular form
    print("\n" + "="*80)
    print("TOP 3 CONTRIBUTORS (HOLDINGS) BY SECTOR")
    print("="*80)
    if holdings_results:
        print(tabulate(holdings_results, headers="keys", tablefmt="grid"))
    else:
        print("No holdings data available")
    print("="*80 + "\n")
    
    # Print sector representation for thematic indices
    print("\n" + "="*80)
    print("SECTOR REPRESENTATION FOR THEMATIC INDICES (TOP 3 SECTORS)")
    print("="*80)
    if sector_results:
        print(tabulate(sector_results, headers="keys", tablefmt="grid"))
    else:
        print("No sector representation data available")
    print("="*80 + "\n")
    
    # Create combined CSV with all 3 holdings combined in one cell + returns data
    combined_csv_filename = f"nifty_sectoral_combined.csv"
    try:
        # Create a mapping of returns data by sector
        returns_by_sector = {}
        for result in results:
            returns_by_sector[result['Index Name']] = result
        
        # Get top 3 holdings per sector
        sector_holdings = {}
        for h in holdings_results:
            sector = h['Sector']
            if sector not in sector_holdings:
                sector_holdings[sector] = []
            sector_holdings[sector].append(h)
        
        # Get top 3 sectors per thematic index
        thematic_sectors = {}
        for s in sector_results:
            index = s['Index Name']
            if index not in thematic_sectors:
                thematic_sectors[index] = []
            thematic_sectors[index].append(s)
        
        # Sort and get top 3 for each sector, combine into single cell
        combined_data = []
        for sector, holdings in sector_holdings.items():
            sorted_holdings = sorted(holdings, key=lambda x: x['Rank'])
            top_3 = sorted_holdings[:3]
            
            # Combine all 3 holdings into a single cell delimited by \n
            holdings_text = "\n".join([
                f"{h['Rank']}: {h['Company']} ({h['Weightage'].rstrip('%') if isinstance(h['Weightage'], str) else h['Weightage']})"
                for h in top_3
            ])
            
            returns = returns_by_sector.get(sector, {})
            
            # Helper function to remove % sign
            def remove_percent(value):
                if isinstance(value, str):
                    return value.rstrip('%')
                return value
            
            # Check if this is a thematic index and add sector representation
            sector_representation_text = ""
            if returns.get('Index Type') == 'Thematic':
                thematic_sector_list = thematic_sectors.get(sector, [])
                if thematic_sector_list:
                    sorted_sectors = sorted(thematic_sector_list, key=lambda x: x['Rank'])
                    sector_representation_text = "\n".join([
                        f"{s['Rank']}: {s['Sector']} ({s['Weight'].rstrip('%') if isinstance(s['Weight'], str) else s['Weight']})"
                        for s in sorted_sectors[:3]
                    ])
            
            combined_row = {
                'Index Type': returns.get('Index Type', 'N/A'), # Add Index Type here
                'Sector': sector,
                'No. of Constituents': returns.get('No. of Constituents', 'N/A'),
                'Launch Date': returns.get('Launch Date', 'N/A'),
                '1 Year Return': remove_percent(returns.get('1 Year Return', 'N/A')),
                '5 Year Return': remove_percent(returns.get('5 Year Return', 'N/A')),
                '5 Year Std Dev': remove_percent(returns.get('5 Year Std Dev', 'N/A')),
                'Beta (NIFTY 50)': returns.get('Beta (NIFTY 50)', 'N/A'),
                'Correlation (NIFTY 50)': returns.get('Correlation (NIFTY 50)', 'N/A'),
                'Top 3 Holdings': holdings_text
            }
            
            # Add sector representation column for thematic indices
            if returns.get('Index Type') == 'Thematic':
                combined_row['Top 3 Sector Representation'] = sector_representation_text
            
            combined_data.append(combined_row)
        
        # Write combined CSV
        with open(combined_csv_filename, 'w', newline='') as csvfile:
            # Determine which columns to use
            has_thematic = any(d.get('Index Type') == 'Thematic' for d in combined_data)
            if has_thematic:
                fieldnames = ['Index Type', 'Sector', 'No. of Constituents', 'Launch Date', '1 Year Return', '5 Year Return', '5 Year Std Dev', 'Beta (NIFTY 50)', 'Correlation (NIFTY 50)', 'Top 3 Holdings', 'Top 3 Sector Representation']
            else:
                fieldnames = ['Index Type', 'Sector', 'No. of Constituents', 'Launch Date', '1 Year Return', '5 Year Return', '5 Year Std Dev', 'Beta (NIFTY 50)', 'Correlation (NIFTY 50)', 'Top 3 Holdings']
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            writer.writerows(combined_data)
        
        print(f"✓ Combined export to: {combined_csv_filename}")
        print(f"  Total rows: {len(combined_data)}")
        
        # Also display combined data in table format
        print("\n" + "="*120)
        print("COMBINED VIEW: TOP 3 HOLDINGS PER SECTOR + PERFORMANCE")
        print("="*120)
        print(tabulate(combined_data, headers="keys", tablefmt="grid"))
        print("="*120 + "\n")
    except Exception as e:
        print(f"✗ Error exporting combined data to CSV: {str(e)}")

if __name__ == "__main__":
    import sys
    
    # Check for cache refresh utility flag
    if "--refresh-cache-only" in sys.argv:
        """
        Standalone utility to refresh the thematic indices cache.
        """
        print("\n" + "="*80)
        print("REFRESHING THEMATIC INDICES CACHE")
        print("="*80)
        
        cache_file = "thematic_indices_cache.json"
        
        # Remove old cache if exists
        if os.path.exists(cache_file):
            os.remove(cache_file)
            print(f"✓ Removed old cache: {cache_file}")
        
        # Fetch fresh data
        print("✓ Fetching fresh data from Nifty website...")
        thematic_indices = fetch_thematic_indices_with_regex(use_cache=False)
        
        if thematic_indices:
            print(f"✓ Successfully fetched {len(thematic_indices)} indices")
            print(f"✓ Cache saved to: {cache_file}")
            print("\nSample indices:")
            for idx, (name, url) in enumerate(list(thematic_indices.items())[:3], 1):
                print(f"  {idx}. {name}")
                print(f"     URL: {url}")
        else:
            print("✗ Failed to fetch indices")
            sys.exit(1)
    
    else:
        # Check if --dynamic flag is provided
        use_dynamic = "--dynamic" in sys.argv or "--fetch-dynamic" in sys.argv or "--refresh" in sys.argv
        download_enabled = "--download-enabled" in sys.argv
        
        if use_dynamic:
            print("\n✓ Dynamic mode enabled: Will fetch thematic indices from Nifty website using regex")
        else:
            print("\n✓ Static mode: Using hardcoded thematic indices list")
            print("  (Use --dynamic flag to fetch indices dynamically)\n")
        
        if download_enabled:
            print("✓ Download mode enabled: PDFs will be downloaded")
        else:
            print("✓ Download mode disabled: PDFs will NOT be downloaded")
            print("  (Use --download-enabled flag to enable downloads)\n")
        
        main(use_dynamic_thematic=use_dynamic, download_enabled=download_enabled)
