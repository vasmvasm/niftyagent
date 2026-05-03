"""
Main agent class for the Nifty Agent
"""

import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END
from state import AgentState
from nodes import router_node, download_pdf_node, should_download_by_flag, extract_text_node, extract_returns_node

logger = logging.getLogger(__name__)


class NiftyAgent:
    """LangGraph Agent for downloading Nifty PDF factsheets"""
    
    def __init__(self):
        self.graph = self._create_graph()
    
    def _create_graph(self) -> StateGraph:
        """Create the LangGraph workflow"""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("router", router_node)
        workflow.add_node("download_pdf", download_pdf_node)
        workflow.add_node("extract_text", extract_text_node)
        workflow.add_node("extract_returns", extract_returns_node)
        
        # Set entry point to router
        workflow.set_entry_point("router")
        
        # Add conditional edges from router based on download_enabled flag
        workflow.add_conditional_edges(
            "router",
            should_download_by_flag,
            {
                "download": "download_pdf",
                "extract": "extract_text"
            }
        )
        
        # Add edge from download to extract_text
        workflow.add_edge("download_pdf", "extract_text")
        
        # Add edge from extract_text to extract_returns
        workflow.add_edge("extract_text", "extract_returns")

        # Add edge from extract_returns to end
        workflow.add_edge("extract_returns", END)
        
        return workflow.compile()
    
    def run(self, pdf_url: str, download_enabled: bool, index_name: str = "") -> Dict[str, Any]:
        """Run the agent to download the PDF"""
        initial_state = AgentState(
            messages=[HumanMessage(content=f"Download PDF from: {pdf_url}")],
            pdf_url=pdf_url,
            download_path="",
            status="starting",
            error="",
            extracted_text="",
            download_enabled=download_enabled,
            index_name=index_name,
            returns_data={},
            holdings_data={}
        )
        
        logger.info("Starting NiftyAgent execution")
        result = self.graph.invoke(initial_state)
        logger.info("NiftyAgent execution completed")
        
        return result

