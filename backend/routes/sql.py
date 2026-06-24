from fastapi import APIRouter
from pydantic import BaseModel
import psycopg2
import cohere
import os
from dotenv import load_dotenv


class QuestionRequest(BaseModel):
    question: str

load_dotenv()

router = APIRouter()

# DB Config
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     os.getenv("DB_PORT", "5433"),
    "dbname":   os.getenv("NLQ_DB_NAME", "nlq_db"),
    "user":     os.getenv("NLQ_DB_USER", "postgres"),
    "password": os.getenv("NLQ_DB_PASSWORD", "")
}

# Cohere client
co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))


def get_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except psycopg2.OperationalError as e:
        return None


def fetch_schema():
    conn = get_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        tables = [row[0] for row in cursor.fetchall()]
        schema_text = "DATABASE SCHEMA:\n\n"
        for table in tables:
            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_name = %s AND table_schema = 'public'
                ORDER BY ordinal_position;
            """, (table,))
            columns = cursor.fetchall()
            col_text = ", ".join([f"{c[0]} ({c[1]})" for c in columns])
            schema_text += f"Table: {table}\nColumns: {col_text}\n\n"
        return schema_text
    except Exception as e:
        return None
    finally:
        conn.close()


def generate_sql(question, schema_text):
    prompt = f"""You are an expert PostgreSQL SQL query writer.
Given the database schema below, write a valid PostgreSQL SELECT query.

STRICT RULES:
- Return ONLY the raw SQL query.
- No explanation, no markdown, no code blocks.
- Only SELECT statements allowed.
- Use exact table and column names from the schema.
- Use JOINs where needed.

{schema_text}

User Question: {question}

SQL Query:"""
    try:
        response = co.chat(
            model="command-r-plus-08-2024",
            messages=[{"role": "user", "content": prompt}]
        )
        sql = response.message.content[0].text.strip()
        if sql.startswith("```"):
            sql = sql.split("\n", 1)[-1]
        if sql.endswith("```"):
            sql = sql.rsplit("```", 1)[0]
        return sql.strip()
    except Exception as e:
        return None


def validate_sql(sql):
    if not sql:
        return False, "SQL is empty."
    sql_upper = sql.upper().strip()
    blocked = ["DROP", "DELETE", "INSERT", "UPDATE", "TRUNCATE", "ALTER", "CREATE"]
    for keyword in blocked:
        if keyword in sql_upper:
            return False, f"Blocked keyword found: {keyword}"
    if not sql_upper.startswith("SELECT"):
        return False, "Only SELECT queries are allowed."
    return True, "SQL is valid."


def execute_sql(sql):
    conn = get_connection()
    if not conn:
        return None, "Database connection failed."
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        result = [dict(zip(columns, row)) for row in rows]
        if not result:
            return None, "Query returned no results."
        return result, None
    except Exception as e:
        return None, f"SQL Execution Error: {e}"
    finally:
        conn.close()


@router.post("/ask/sql")
def ask_sql(payload: QuestionRequest):
    question = payload.question
    if not question:
        return {"error": "Question is required."}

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

    return {
        "question": question,
        "generated_sql": sql,
        "result": result
    }