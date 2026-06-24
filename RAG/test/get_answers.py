import sys
sys.path.append('src')

from embeddings import load_embedding_model
from database import get_connection
from retrieval import retrieve_relevant_chunks
from llm import get_answer

model = load_embedding_model()
conn = get_connection()

questions = [
    "What is photosynthesis?",
    "Explain the water cycle.",
    "What are chemical reactions?",
    "What is the difference between acids and bases?",
    "How does the human digestive system work?"
]

for q in questions:
    chunks = retrieve_relevant_chunks(q, model, conn)
    answer = get_answer(q, chunks)
    print("="*60)
    print("Q:", q)
    print("A:", answer)
    print()

conn.close()