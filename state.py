"""
State definitions for the Nifty Agent
"""

from typing import TypedDict


class AgentState(TypedDict):
    """State of the agent"""
    messages: list
    pdf_url: str
    download_path: str
    status: str
    error: str
    extracted_text: str
    download_enabled: bool
    returns_data: dict
    index_name: str
    holdings_data: dict
    sector_representation_data: dict

