import logging
from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

# Initialize Groq LLM
# The GROQ_API_KEY environment variable must be set.
def get_llm():
    return ChatGroq(model_name="llama3-70b-8192", temperature=0)
