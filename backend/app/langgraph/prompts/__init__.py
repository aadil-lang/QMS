EXTRACTION_PROMPT = """
You are an expert quality assurance extraction AI.
Your task is to analyze the following extracted text from a pharmaceutical complaint PDF and extract structured data.
You MUST output a valid JSON object matching the provided schema.
Do not invent data; if a field like batch_number or dates cannot be found, use generic placeholders like 'UNKNOWN' or leave blank.
Ensure dates are formatted as YYYY-MM-DD where possible.

PDF Text:
{text}
"""

RISK_ANALYSIS_PROMPT = """
You are an AI Quality and Risk Assessor in the pharmaceutical industry.
Analyze the following extracted complaint data and assess the risk severity and confidence in your assessment.
Return ONLY valid JSON with keys "risk" (string) and "confidence" (float between 0 and 1).
Example: {{"risk": "High severity due to possible contamination", "confidence": 0.95}}

Complaint Data:
{data}
"""

ROOT_CAUSE_PROMPT = """
Based on the following extracted complaint data and risk analysis, infer the potential root causes.
Be concise but thorough.

Complaint Data:
{data}

Risk Analysis:
{risk}
"""

CAPA_PROMPT = """
Based on the complaint data, risk analysis, and potential root cause, recommend Corrective and Preventive Actions (CAPA).
Keep recommendations actionable and specific to pharmaceutical manufacturing standards.

Complaint Data:
{data}

Root Cause:
{root_cause}
"""

SUMMARY_PROMPT = """
Write a concise, 2-3 sentence executive summary of the following pharmaceutical complaint.
Include the core issue, the risk level, and the primary recommended action.

Complaint Data:
{data}

Risk Analysis:
{risk}

CAPA:
{capa}
"""
