from fastapi import FastAPI
from routes.sql import router as sql_router
from routes.rag import router as rag_router
from routes.agent import router as agent_router

app = FastAPI(
    title="Bizmetric Internship API",
    description="Two endpoints — NLQ to SQL and RAG model",
    version="1.0.0"
)

# Register routes
# app.include_router(sql_router)
# app.include_router(rag_router)
app.include_router(agent_router)

@app.get("/")
def root():
    return {"message": "API is running. Use /ask/sql or /ask/rag"}