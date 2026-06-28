
#LangChain-powered AI features using Groq (llama-3.1-8b-instant).

from __future__ import annotations
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()  # reads GROQ_API_KEY from .env into os.environ

# Setup LLM instance 
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    api_key=api_key,
    temperature=0.2,   
    max_tokens=256,
)

# Feature 1 — Risk Scoring

_RISK_PROMPT = PromptTemplate(
    input_variables=["asset_type", "value", "metadata"],
    template=(
        "You are a cybersecurity analyst.\n"
        "Assess the risk of the following asset and write exactly 2 concise sentences.\n"
        "Sentence 1: describe the primary threat vector.\n"
        "Sentence 2: state the recommended mitigation.\n\n"
        "Asset type : {asset_type}\n"
        "Asset value: {value}\n"
        "Metadata   : {metadata}\n\n"
        "Risk summary:"
    ),
)

_risk_chain = _RISK_PROMPT | llm | StrOutputParser()

async def assess_risk(asset_type: str, value: str, metadata: dict) -> str:
    summary: str = await _risk_chain.ainvoke(
        {
            "asset_type": asset_type,
            "value": value,
            "metadata": str(metadata) if metadata else "{}",
        }
    )
    return summary.strip()

# Feature 2 — Environment Categorization

_CATEGORIZE_PROMPT = PromptTemplate(
    input_variables=["value"],
    template=(
        "You are an infrastructure classification assistant.\n"
        "Based on the asset value below, decide whether it belongs to a\n"
        "production, staging, or development environment.\n\n"
        "Rules:\n"
        "- Reply with ONLY one word: prod, staging, or dev.\n"
        "- Do not add any explanation, punctuation, or extra text.\n\n"
        "Asset value: {value}\n\n"
        "Category:"
    ),
)

_VALID_CATEGORIES = {"prod", "staging", "dev"}

_categorize_chain = _CATEGORIZE_PROMPT | llm | StrOutputParser()

async def categorize_asset(value: str) -> str:
    raw: str = await _categorize_chain.ainvoke({"value": value})
    category = raw.strip().lower().rstrip(".")

    if category not in _VALID_CATEGORIES:
        for token in _VALID_CATEGORIES:
            if token in category:
                return token
        return "dev"

    return category