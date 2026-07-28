import json
import logging
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.prompts import (
    EXTRACTION_PROMPT,
    RISK_ANALYSIS_PROMPT,
    ROOT_CAUSE_PROMPT,
    CAPA_PROMPT,
    SUMMARY_PROMPT
)

logger = logging.getLogger(__name__)

# Initialize Groq LLM
# The GROQ_API_KEY environment variable must be set.
llm = ChatGroq(model_name="llama3-70b-8192", temperature=0)

def extract_node(state: ComplaintState) -> ComplaintState:
    """Extracts structured JSON from PDF text."""
    logger.info("Executing extract_node")
    try:
        # Use LangChain's with_structured_output to force ExtractionSchema
        structured_llm = llm.with_structured_output(ExtractionSchema)
        prompt = PromptTemplate.from_template(EXTRACTION_PROMPT)
        chain = prompt | structured_llm
        
        extracted_data = chain.invoke({"text": state["pdf_text"]})
        state["extracted_data"] = extracted_data
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        state["error"] = str(e)
    
    return state

def validation_node(state: ComplaintState) -> ComplaintState:
    """Validates the extracted data for completeness."""
    logger.info("Executing validation_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    ext = state["extracted_data"]
    issues = []
    if ext.batch_number in ["UNKNOWN", "", None]:
        issues.append("Missing batch number")
    if ext.manufacturing_date in ["UNKNOWN", "", None]:
        issues.append("Missing manufacturing date")
    
    state["validation_results"] = {
        "valid": len(issues) == 0,
        "issues": issues
    }
    return state

def analyze_risk_node(state: ComplaintState) -> ComplaintState:
    """Analyzes risk and confidence."""
    logger.info("Executing analyze_risk_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        prompt = PromptTemplate.from_template(RISK_ANALYSIS_PROMPT)
        # We expect a JSON response. LangChain JSONOutputParser or just raw text to JSON.
        chain = prompt | llm
        
        result = chain.invoke({"data": state["extracted_data"].model_dump_json()})
        
        # Parse the JSON response
        try:
            # Clean possible markdown formatting
            content = result.content.strip()
            if content.startswith("```json"):
                content = content.split("```json")[1].split("```")[0].strip()
            
            risk_data = json.loads(content)
            state["risk_analysis"] = risk_data
        except json.JSONDecodeError:
            # Fallback if the LLM didn't return pure JSON
            state["risk_analysis"] = {"risk": result.content, "confidence": 0.5}

    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        state["error"] = str(e)

    return state

def root_cause_node(state: ComplaintState) -> ComplaintState:
    """Infers potential root causes."""
    logger.info("Executing root_cause_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        prompt = PromptTemplate.from_template(ROOT_CAUSE_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({
            "data": state["extracted_data"].model_dump_json(),
            "risk": json.dumps(state.get("risk_analysis", {}))
        })
        
        state["root_cause"] = result.content
    except Exception as e:
        logger.error(f"Root cause analysis failed: {e}")
        state["error"] = str(e)

    return state

def capa_node(state: ComplaintState) -> ComplaintState:
    """Recommends CAPA."""
    logger.info("Executing capa_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        prompt = PromptTemplate.from_template(CAPA_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({
            "data": state["extracted_data"].model_dump_json(),
            "root_cause": state.get("root_cause", "")
        })
        
        state["capa"] = result.content
    except Exception as e:
        logger.error(f"CAPA recommendation failed: {e}")
        state["error"] = str(e)

    return state

def summary_node(state: ComplaintState) -> ComplaintState:
    """Generates a concise executive summary."""
    logger.info("Executing summary_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        prompt = PromptTemplate.from_template(SUMMARY_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({
            "data": state["extracted_data"].model_dump_json(),
            "risk": json.dumps(state.get("risk_analysis", {})),
            "capa": state.get("capa", "")
        })
        
        state["summary"] = result.content
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        state["error"] = str(e)

    return state
