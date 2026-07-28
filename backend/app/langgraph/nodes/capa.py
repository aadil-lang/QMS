import logging
from pydantic import ValidationError
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client
from app.schemas.ai_responses import CAPAResponse

from typing import Any, Dict

logger = logging.getLogger(__name__)

async def capa_node(state: ComplaintState) -> Dict[str, Any]:
    """Recommends CAPA using strongly typed Response pattern."""
    logger.info("Executing capa_node")
    if state.errors or not state.complaint_fields:
        return {}

    try:
        # Join root causes into a readable string for the CAPA prompt
        if state.root_cause_response and state.root_cause_response.probable_root_causes:
            rc_str = "\n".join(f"- {rc}" for rc in state.root_cause_response.probable_root_causes)
        else:
            rc_str = "No root causes identified."

        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "capa",
            data=state.complaint_fields.model_dump_json(),
            root_cause=rc_str
        )
        
        ai_client = get_ai_client()
        capa_resp = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=CAPAResponse
        )
        
        return {"capa_response": capa_resp}
    except ValidationError as e:
        logger.error(f"Validation failed during CAPA generation: {e}")
        return {"errors": [f"CAPA validation failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"CAPA recommendation failed: {e}")
        return {"errors": [f"CAPA failed: {str(e)}"]}
