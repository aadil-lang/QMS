import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompts import RISK_ANALYSIS_PROMPT
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def risk_node(state: ComplaintState) -> ComplaintState:
    """Analyzes risk and confidence."""
    logger.info("Executing risk_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        llm = get_llm()
        prompt = PromptTemplate.from_template(RISK_ANALYSIS_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({"data": state["extracted_data"].model_dump_json()})
        
        # Parse the JSON response
        try:
            content = result.content.strip()
            if content.startswith("```json"):
                content = content.split("```json")[1].split("```")[0].strip()
            
            risk_data = json.loads(content)
            state["risk_analysis"] = risk_data
        except json.JSONDecodeError:
            state["risk_analysis"] = {"risk": result.content, "confidence": 0.5}

    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        state["error"] = f"Risk analysis failed: {str(e)}"

    return state
