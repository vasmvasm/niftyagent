"""
Workflow nodes for the Nifty Agent
"""

import os
import requests
import logging
from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from state import AgentState

logger = logging.getLogger(__name__)


def router_node(state: AgentState) -> AgentState:
    """Router node that determines workflow path based on download_enabled flag"""
    # Load environment variables from .env file
    load_dotenv()
    return state


def download_pdf_node(state: AgentState) -> AgentState:
    """Node to download the PDF from the given URL"""
    
    try:
        # Use the specified download directory
        download_dir = "/home/vasmvasm/niftydocs/sectoral/"
        
        # Create directory if it doesn't exist
        os.makedirs(download_dir, exist_ok=True)
        
        # Download the PDF with proper headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(state['pdf_url'], stream=True, timeout=60, headers=headers, allow_redirects=True)
        response.raise_for_status()
        
        # Generate filename from index name if available, otherwise from URL
        if state.get('index_name'):
            pdf_filename = f"{state['index_name'].lower().replace(' ', '_').replace('&', 'and')}_factsheet.pdf"
        else:
            # Fallback to extracting from URL
            pdf_filename = state['pdf_url'].split('/')[-1]
        
        pdf_path = os.path.join(download_dir, pdf_filename)
        
        with open(pdf_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        # Update state
        state["download_path"] = pdf_path
        state["status"] = "success"
        state["messages"].append(
            AIMessage(content=f"Successfully downloaded PDF to: {pdf_path}")
        )
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Failed to download PDF: {str(e)}"
        logger.error(error_msg)
        state["status"] = "error"
        state["error"] = error_msg
        state["messages"].append(AIMessage(content=error_msg))
        
    except Exception as e:
        error_msg = f"Unexpected error during download: {str(e)}"
        logger.error(error_msg)
        state["status"] = "error"
        state["error"] = error_msg
        state["messages"].append(AIMessage(content=error_msg))
    
    return state


def should_download_by_flag(state: AgentState) -> str:
    """Conditional edge to determine if we should proceed with download based on flag"""
    if state["download_enabled"]:
        return "download"
    else:
        return "extract"


def extract_text_node(state: AgentState) -> AgentState:
    """Node to extract text from the downloaded PDF using pdfplumber"""
    
    try:
        # Check if we have a download path
        pdf_path = state.get("download_path")
        
        # If no download path, check if file exists in download directory
        if not pdf_path:
            download_dir = "/home/vasmvasm/niftydocs/sectoral/"
            # Generate filename from index name if available, otherwise from URL
            if state.get('index_name'):
                pdf_filename = f"{state['index_name'].lower().replace(' ', '_').replace('&', 'and')}_factsheet.pdf"
            else:
                # Fallback to extracting from URL
                pdf_filename = state['pdf_url'].split('/')[-1]
            
            potential_path = os.path.join(download_dir, pdf_filename)
            
            if os.path.exists(potential_path):
                pdf_path = potential_path
            else:
                # If no download path and no existing file, skip extraction
                state["extracted_text"] = ""
                state["messages"].append(
                    AIMessage(content="No PDF file to extract text from")
                )
                return state
        
        # Try to import pdfplumber for PDF text extraction
        try:
            import pdfplumber
        except ImportError:
            # Fallback to PyPDF2
            try:
                import PyPDF2
                extracted_text = ""
                with open(pdf_path, 'rb') as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    
                    for page_num in range(len(pdf_reader.pages)):
                        page = pdf_reader.pages[page_num]
                        extracted_text += page.extract_text()
                
                state["extracted_text"] = extracted_text
                state["messages"].append(
                    AIMessage(content=f"Successfully extracted text from PDF ({len(extracted_text)} characters)")
                )
                return state
            except ImportError:
                state["extracted_text"] = "PDF extraction requires pdfplumber or PyPDF2 library"
                state["messages"].append(
                    AIMessage(content="PDF text extraction not available")
                )
                return state
        
        # Extract text from PDF using pdfplumber
        extracted_text = ""
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                # Extract text
                page_text = page.extract_text()
                extracted_text += page_text + "\n"
                
                # Extract tables if present
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        extracted_text += "\n--- TABLE ---\n"
                        for row in table:
                            extracted_text += " | ".join(str(cell) if cell else "" for cell in row) + "\n"
                        extracted_text += "\n"
        
        state["extracted_text"] = extracted_text
        state["messages"].append(
            AIMessage(content=f"Successfully extracted text from PDF ({len(extracted_text)} characters)")
        )
        
    except FileNotFoundError as e:
        error_msg = f"PDF file not found: {str(e)}"
        logger.error(error_msg)
        state["status"] = "error"
        state["error"] = error_msg
        state["messages"].append(AIMessage(content=error_msg))
        
    except Exception as e:
        error_msg = f"Error extracting text from PDF: {str(e)}"
        logger.error(error_msg)
        state["status"] = "error"
        state["error"] = error_msg
        state["messages"].append(AIMessage(content=error_msg))
    
    return state


def extract_returns_node(state: AgentState) -> AgentState:
    """Node to extract returns data, 5-year standard deviation, top 3 holdings, and sector representation from PDF using GPT-4 mini"""
    
    try:
        # Initialize the LLM
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        
        # Prepare the prompt to extract both returns and holdings
        prompt = f"""Extract the following information from the provided PDF text:

1. No. of Constituents (number of holdings in the index)
2. Launch Date (date when the index was launched)
3. 1 Year Total Return (as a percentage)
4. 5 Year Total Return (as a percentage or CAGR)
5. 5 Year Standard Deviation (as a percentage)
6. 5 Year Beta (NIFTY 50) (the beta relative to NIFTY 50 for the 5-year period, usually a decimal number)
7. 5 Year Correlation (NIFTY 50) (the correlation with NIFTY 50 for the 5-year period, usually a decimal number between 0 and 1)
8. Top 3 Holdings/Constituents with their weightage (as percentages)
9. Top 3 Sector Representation with their weights (if available, typically for thematic indices)

IMPORTANT: For Beta and Correlation, ensure you extract the 5-YEAR values specifically, not any other time period.

PDF Content:
{state.get('extracted_text', '')}

Please respond in JSON format with the following structure:
{{
    "no_of_constituents": "number or null",
    "launch_date": "date string or null",
    "one_year_return": "value with % sign",
    "five_year_return": "value with % sign",
    "five_year_std_dev": "value with % sign",
    "five_year_beta_nifty50": "5-year beta value or null",
    "five_year_correlation_nifty50": "5-year correlation value or null",
    "top_holdings": [
        {{"company_name": "Name1", "weightage": "X.XX%"}},
        {{"company_name": "Name2", "weightage": "Y.YY%"}},
        {{"company_name": "Name3", "weightage": "Z.ZZ%"}}
    ],
    "sector_representation": [
        {{"sector_name": "Sector1", "weight": "X.XX%"}},
        {{"sector_name": "Sector2", "weight": "Y.YY%"}},
        {{"sector_name": "Sector3", "weight": "Z.ZZ%"}}
    ]
}}

If a value is not found, use null. Make sure to extract the exact top 3 holdings with their weightages and top 3 sectors with their weights. 
CRITICAL: Extract ONLY the 5-YEAR Beta and Correlation values, not 1-year or other periods."""

        # Call the LLM
        response = llm.invoke(prompt)
        response_text = response.content
        
        # Try to parse JSON response
        import json
        try:
            # Extract JSON from response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                extracted_data = json.loads(json_str)
            else:
                extracted_data = {
                    "no_of_constituents": "Not found",
                    "launch_date": "Not found",
                    "one_year_return": "Not found",
                    "five_year_return": "Not found",
                    "five_year_std_dev": "Not found",
                    "five_year_beta_nifty50": "Not found",
                    "five_year_correlation_nifty50": "Not found",
                    "top_holdings": [],
                    "sector_representation": []
                }
        except json.JSONDecodeError:
            extracted_data = {
                "no_of_constituents": "Not found",
                "launch_date": "Not found",
                "one_year_return": "Not found",
                "five_year_return": "Not found",
                "five_year_std_dev": "Not found",
                "five_year_beta_nifty50": "Not found",
                "five_year_correlation_nifty50": "Not found",
                "top_holdings": [],
                "sector_representation": []
            }
        
        # Separate returns and holdings data
        returns_data = {
            "no_of_constituents": extracted_data.get("no_of_constituents", "Not found"),
            "launch_date": extracted_data.get("launch_date", "Not found"),
            "one_year_return": extracted_data.get("one_year_return", "Not found"),
            "five_year_return": extracted_data.get("five_year_return", "Not found"),
            "five_year_std_dev": extracted_data.get("five_year_std_dev", "Not found"),
            "five_year_beta_nifty50": extracted_data.get("five_year_beta_nifty50", "Not found"),
            "five_year_correlation_nifty50": extracted_data.get("five_year_correlation_nifty50", "Not found")
        }
        
        holdings_data = {
            "top_holdings": extracted_data.get("top_holdings", [])
        }
        
        sector_representation_data = {
            "sector_representation": extracted_data.get("sector_representation", [])
        }
        
        # Update state with extracted data
        state["returns_data"] = returns_data
        state["holdings_data"] = holdings_data
        state["sector_representation_data"] = sector_representation_data
        state["status"] = "success"
        
        # Format holdings for message
        holdings_str = "None"
        if holdings_data.get("top_holdings"):
            holdings_str = ", ".join([f"{h.get('company_name', 'N/A')} ({h.get('weightage', 'N/A')})" for h in holdings_data["top_holdings"]])
        
        # Format sectors for message
        sectors_str = "None"
        if sector_representation_data.get("sector_representation"):
            sectors_str = ", ".join([f"{s.get('sector_name', 'N/A')} ({s.get('weight', 'N/A')})" for s in sector_representation_data["sector_representation"]])
        
        state["messages"].append(
            AIMessage(content=f"Extracted returns - 1Y: {returns_data.get('one_year_return', 'N/A')}, 5Y: {returns_data.get('five_year_return', 'N/A')}, StdDev: {returns_data.get('five_year_std_dev', 'N/A')}, Beta: {returns_data.get('five_year_beta_nifty50', 'N/A')}, Correlation: {returns_data.get('five_year_correlation_nifty50', 'N/A')} | Top Holdings: {holdings_str} | Sectors: {sectors_str}")
        )
        
    except Exception as e:
        error_msg = f"Error extracting data with GPT-4 mini: {str(e)}"
        logger.error(error_msg)
        state["status"] = "error"
        state["error"] = error_msg
        state["messages"].append(AIMessage(content=error_msg))
    
    return state

