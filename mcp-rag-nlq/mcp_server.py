import os
import re
import psycopg2
import cohere
from dotenv import load_dotenv
from fastmcp import FastMCP
from sentence_transformers import SentenceTransformer


load_dotenv()

mcp = FastMCP("SmartAgent")
co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))
rag_model = SentenceTransformer("BAAI/bge-base-en-v1.5")  # load once at startup, not per request

RAG_DB = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     os.getenv("DB_PORT", "5433"),
    "dbname":   os.getenv("RAG_DB_NAME", "rag_db"),
    "user":     os.getenv("RAG_DB_USER", "postgres"),
    "password": os.getenv("RAG_DB_PASSWORD", "")
}






@mcp.tool()
def ask_rag(question: str) -> str:
    """Use this to answer questions related to educational topics, science, history, geography, biology, concepts from textbooks and documents. Use this when the question is about knowledge, definitions, explanations, or concepts."""

    conn = psycopg2.connect(**RAG_DB)

    query = "Represent this sentence for searching relevant passages: " + question  # BGE model needs this prefix for queries
    embedding = rag_model.encode(query, normalize_embeddings=True).tolist()

    cur = conn.cursor()
    cur.execute("""
        SELECT content, filename, page_number,
               1 - (embedding <=> %s::vector) AS similarity
        FROM ncert_chunks
        ORDER BY embedding <=> %s::vector
        LIMIT 5;
    """, (embedding, embedding))  # cosine similarity search using pgvector

    rows = cur.fetchall()
    cur.close()
    conn.close()

    if not rows:
        return "No relevant content found in documents."

    context = ""
    for i, row in enumerate(rows):
        context += f"Passage {i+1} (Source: {row[1]}, Page {row[2]}):\n{row[0]}\n\n"

    response = co.chat(
        model="command-r-plus-08-2024",
        messages=[
            {"role": "system", "content": "Answer using the passages provided. Mention source and page number at the end."},
            {"role": "user", "content": f"Passages:\n{context}\nQuestion: {question}"}
        ]
    )
    return response.message.content[0].text


@mcp.tool()
def ask_nlq(question: str) -> str:
    """ALWAYS use this tool when the question mentions anything about employees, salary, earnings, who earns, departments, projects, headcount, or any database records. This tool queries a live database and returns real data."""
    conn = psycopg2.connect(**{
        "host":     os.getenv("DB_HOST", "localhost"),
        "port":     os.getenv("DB_PORT", "5433"),
        "dbname":   os.getenv("NLQ_DB_NAME", "nlq_db"),
        "user":     os.getenv("NLQ_DB_USER", "postgres"),
        "password": os.getenv("NLQ_DB_PASSWORD", "")
    })

    # fetch schema so LLM knows table structure
    cursor = conn.cursor()
    cursor.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public' ORDER BY table_name;
    """)
    tables = [row[0] for row in cursor.fetchall()]
    schema_text = "DATABASE SCHEMA:\n\n"
    for table in tables:
        cursor.execute("""
            SELECT column_name, data_type FROM information_schema.columns
            WHERE table_name = %s AND table_schema = 'public'
            ORDER BY ordinal_position;
        """, (table,))
        columns = cursor.fetchall()
        col_text = ", ".join([f"{c[0]} ({c[1]})" for c in columns])
        schema_text += f"Table: {table}\nColumns: {col_text}\n\n"

    # generate SQL from question using Cohere
    sql_response = co.chat(
        model="command-r-plus-08-2024",
        messages=[{"role": "user", "content": f"""You are a PostgreSQL expert.
{schema_text}
Write a valid SELECT query for: {question}
Return ONLY the raw SQL, no explanation, no markdown."""}]
    )
    sql = sql_response.message.content[0].text.strip()
    if sql.startswith("```"):
        sql = sql.split("\n", 1)[-1]
    if sql.endswith("```"):
        sql = sql.rsplit("```", 1)[0]
    sql = sql.strip()

    # execute generated SQL
    cursor.execute(sql)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    result = [dict(zip(columns, row)) for row in rows]
    conn.close()

    # convert result to friendly answer
    response = co.chat(
        model="command-r-plus-08-2024",
        messages=[{"role": "user", "content": f'Question: "{question}"\nSQL Result: {result}\nWrite a short friendly answer in 1-3 sentences.'}]
    )
    return response.message.content[0].text


if __name__ == "__main__":
    mcp.run()