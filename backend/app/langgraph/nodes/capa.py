import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

from typing import Any, Dict

logger = logging.getLogger(__name__)

async def capa_node(state: ComplaintState) -> Dict[str, Any]:
    """Recommends CAPA."""
    logger.info("Executing capa_node")
    if state.errors or not state.complaint_fields:
        return {}

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "capa",
            data=state.complaint_fields.model_dump_json(),
            root_cause=state.root_cause or ""
        )
        
        ai_client = get_ai_client()
        result = await ai_client.generate(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt
        )
        
        return {"capa": result}
    except Exception as e:
        logger.error(f"CAPA recommendation failed: {e}")
        return {"errors": [f"CAPA failed: {str(e)}"]}
