from fastapi import APIRouter
from pydantic import BaseModel
import cohere
import json
import os
import sys
from dotenv import load_dotenv

from routes.sql import fetch_schema, generate_sql, validate_sql, execute_sql
from routes.rag import get_rag_connection, model as bge_model

RAG_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "RAG", "src")
sys.path.append(RAG_PATH)
from retrieval import retrieve_relevant_chunks  # type: ignore
from llm import get_answer  # type: ignore

load_dotenv()
router = APIRouter()


# NLQ tool — converts natural language to SQL and fetches result
def execute_nlq(question: str) -> dict:
    schema = fetch_schema()
    sql = generate_sql(question, schema)
    is_valid, reason = validate_sql(sql)
    if not is_valid:
        return {"error": reason}
    result, error = execute_sql(sql)
    return {"error": error} if error else {"sql": sql, "result": result}


# RAG tool — searches NCERT documents and returns answer
def execute_rag(question: str) -> dict:
    conn = get_rag_connection()
    if not conn:
        return {"error": "RAG DB connection failed."}
    try:
        chunks = retrieve_relevant_chunks(question, bge_model, conn)
        if not chunks:
            return {"error": "No relevant chunks found."}
        return {"answer": get_answer(question, chunks)}
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()


# Registry — add new tools here only, nothing else in the code changes
TOOLS_REGISTRY = {
    "execute_nlq": {
        "function": execute_nlq,
        "schema": {
            "name": "execute_nlq",
            "description": "Use for questions about employees, departments, projects, or any company database data.",
            "parameter_definitions": {
                "question": {"description": "User question for the database", "type": "str", "required": True}
            }
        }
    },
    "execute_rag": {
        "function": execute_rag,
        "schema": {
            "name": "execute_rag",
            "description": "Use for academic questions from NCERT — science, physics, chemistry, biology.",
            "parameter_definitions": {
                "question": {"description": "User question to search in documents", "type": "str", "required": True}
            }
        }
    }
}


class Agent:

    def __init__(self, registry: dict):
        self.co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))
        self.model = "command-r-plus-08-2024"
        self.registry = registry
        self.cohere_tools = [meta["schema"] for meta in registry.values()]
        self.preamble = (
            "You are an intelligent agent. Analyze the user question. "
            "Pick the most appropriate tool. Never guess — only answer from tool results."
        )

    def run(self, question: str) -> dict:
        messages = [{"role": "user", "content": question}]

        # Turn 1 — Cohere decides which tool to use
        response = self.co.chat(
            model=self.model,
            messages=messages,
            preamble=self.preamble,
            tools=self.cohere_tools
        )

        # No tool needed — Cohere answered directly
        if not response.message.tool_calls:
            return {"question": question, "answer": response.message.content[0].text.strip()}

        # Agent runs each tool Cohere selected
        tool_results = []
        routed_to = []

        for tool_call in response.message.tool_calls:
            name = tool_call.function.name
            args = tool_call.function.arguments
            if isinstance(args, str):
                args = json.loads(args)
            routed_to.append(name)
            result = self.registry[name]["function"](**args)
            tool_results.append({"call": tool_call, "outputs": [result]})

        # Append tool decision and results to conversation
        messages.append({"role": "assistant", "tool_calls": response.message.tool_calls, "tool_plan": response.message.tool_plan})
        messages.append({"role": "tool", "tool_results": tool_results})

        # Turn 2 — Cohere builds final answer from tool results
        final = self.co.chat(
            model=self.model,
            messages=messages,
            preamble=self.preamble,
            tools=self.cohere_tools
        )

        return {
            "question": question,
            "routed_to": routed_to[0] if len(routed_to) == 1 else routed_to,
            "answer": final.message.content[0].text.strip()
        }


# Agent initialized once when app starts
agent = Agent(registry=TOOLS_REGISTRY)


class QuestionRequest(BaseModel):
    question: str


@router.post("/ask/agent")
def ask_agent(payload: QuestionRequest):
    return agent.run(payload.question)