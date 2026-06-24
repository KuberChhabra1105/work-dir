from fastapi import APIRouter
from pydantic import BaseModel
import psycopg2
import os
import sys
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

RAG_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "RAG", "src")
sys.path.append(RAG_PATH)

from retrieval import retrieve_relevant_chunks
from llm import get_answer

router = APIRouter()

model = SentenceTransformer("BAAI/bge-base-en-v1.5")

RAG_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     os.getenv("DB_PORT", "5433"),
    "dbname":   os.getenv("RAG_DB_NAME", "rag_db"),
    "user":     os.getenv("RAG_DB_USER", "postgres"),
    "password": os.getenv("RAG_DB_PASSWORD", "")
}

class QuestionRequest(BaseModel):
    question: str

def get_rag_connection():
    try:
        conn = psycopg2.connect(**RAG_DB_CONFIG)
        return conn
    except psycopg2.OperationalError as e:
        return None

@router.post("/ask/rag")
def ask_rag(payload: QuestionRequest):
    question = payload.question
    if not question:
        return {"error": "Question is required."}

    conn = get_rag_connection()
    if not conn:
        return {"error": "RAG database connection failed."}

    try:
        chunks = retrieve_relevant_chunks(question, model, conn)
        if not chunks:
            return {"error": "No relevant chunks found."}

        answer = get_answer(question, chunks)

        return {
            "question": question,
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
        return {"error": f"RAG pipeline error: {str(e)}"}
    finally:
        conn.close()