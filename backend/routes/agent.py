from fastapi import APIRouter
from pydantic import BaseModel
import cohere
import os
from dotenv import load_dotenv

# Import existing pipelines directly — no rewriting
from routes.sql import fetch_schema, generate_sql, validate_sql, execute_sql
from routes.rag import get_rag_connection, model as bge_model

import sys
RAG_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "RAG", "src")
sys.path.append(RAG_PATH)
from retrieval import retrieve_relevant_chunks  # type: ignore
from llm import get_answer  # type: ignore

load_dotenv()

router = APIRouter()

co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))


# ── TOOL FUNCTIONS ───────────────────────────────────────────
# These are thin wrappers — actual logic lives in sql.py and rag.py

def run_nlq(question: str) -> dict:
    """Runs the NLQ pipeline using existing sql.py functions."""
    schema_text = fetch_schema()
    if not schema_text:
        return {"error": "Could not fetch schema."}

    sql = generate_sql(question, schema_text)
    if not sql:
        return {"error": "SQL generation failed."}

    is_valid, reason = validate_sql(sql)
    if not is_valid:
        return {"error": f"Validation failed: {reason}"}

    result, error = execute_sql(sql)
    if error:
        return {"error": error}

    return {"generated_sql": sql, "result": result}


def run_rag(question: str) -> dict:
    """Runs the RAG pipeline using existing rag.py functions."""
    conn = get_rag_connection()
    if not conn:
        return {"error": "RAG database connection failed."}
    try:
        chunks = retrieve_relevant_chunks(question, bge_model, conn)
        if not chunks:
            return {"error": "No relevant chunks found."}
        answer = get_answer(question, chunks)
        return {
            "answer": answer,
            "sources": [
                {
                    "filename": c["filename"],
                    "page_number": c["page_number"],
                    "similarity": c["similarity"]
                }
                for c in chunks
            ]
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()


# ── TOOL REGISTRY ────────────────────────────────────────────
# To add a new tool — add one entry here, nothing else changes

TOOLS = [
    {
        "name": "NLQ",
        "description": "Use this for questions about employees, departments, projects, salaries, or any company database information.",
        "function": run_nlq
    },
    {
        "name": "RAG",
        "description": "Use this for questions from NCERT textbooks about science, physics, chemistry, biology, or any academic topic.",
        "function": run_rag
    },
]


# ── AGENT CORE ───────────────────────────────────────────────
# Reads TOOLS registry dynamically
# Cohere selects the right tool based on question
def run_agent(question: str) -> dict:

    # Step 1 — Build tool descriptions from registry
    tool_descriptions = ""
    for i, tool in enumerate(TOOLS):
        tool_descriptions += f"{i+1}. {tool['name']}: {tool['description']}\n"

    # Step 2 — Ask Cohere which tools are needed
    # Can return one tool or multiple (comma separated)
    classifier_prompt = f"""You are an intelligent agent router.

TOOLS AVAILABLE:
{tool_descriptions}

RULES:
- Questions about employees, salaries, departments, projects — use NLQ
- Questions about science, chemistry, physics, biology, academics — use RAG
- If the question asks about BOTH database and academic topics — return BOTH tools
- Reply with tool names only, comma separated if multiple
- Example single: NLQ
- Example multiple: NLQ, RAG

Question: {question}

Tools to use:"""

    response = co.chat(
        model="command-r-plus-08-2024",
        messages=[{"role": "user", "content": classifier_prompt}]
    )

    chosen_names = response.message.content[0].text.strip().upper()

    # Step 3 — Find all matching tools from registry
    selected_tools = []
    for tool in TOOLS:
        if tool["name"] in chosen_names:
            selected_tools.append(tool)

    if not selected_tools:
        return {
            "question": question,
            "routed_to": "UNKNOWN",
            "error": "Could not determine which tool to use."
        }

    # Step 4 — Run all selected tools and collect results
    all_results = {}
    for tool in selected_tools:
        all_results[tool["name"]] = tool["function"](question)

    # Step 5 — If only one tool was used, return directly
    if len(selected_tools) == 1:
        tool = selected_tools[0]
        return {
            "question": question,
            "routed_to": tool["name"],
            **all_results[tool["name"]]
        }

    # Step 6 — Multiple tools used — combine results using Cohere
    combined_context = f"Question: {question}\n\n"

    for tool_name, result in all_results.items():
        combined_context += f"--- {tool_name} RESULT ---\n"
        combined_context += str(result)
        combined_context += "\n\n"

    combine_prompt = f"""You are a helpful assistant.
    You have gathered information from multiple sources to answer a user's question.

    Question: {question}

    Information gathered:
    {combined_context}

    Instructions:
    - Answer only what was asked
    - Do not mention tools or system internals
    - Mention sources at the end if available
    - Keep it clear and simple

    Final Answer:"""

    final_response = co.chat(
        model="command-r-plus-08-2024",
        messages=[{"role": "user", "content": combine_prompt}]
    )

    final_answer = final_response.message.content[0].text.strip()

    return {
        "question": question,
        "routed_to": [tool["name"] for tool in selected_tools],
        "combined_answer": final_answer,
        "details": all_results
    }

# ── ENDPOINT ─────────────────────────────────────────────────

class QuestionRequest(BaseModel):
    question: str


@router.post("/ask/agent")
def ask_agent(payload: QuestionRequest):
    return run_agent(payload.question)