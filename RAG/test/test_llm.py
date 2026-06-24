import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from embeddings import load_embedding_model
from database import get_connection
from retrieval import retrieve_relevant_chunks
from llm import get_answer

# Load everything
model = load_embedding_model()
conn = get_connection()

# Test all 4 questions
questions = [
    " what consist of long wire wound in the form of a helix where the neighbouring turns are closely spaced?"

]

for question in questions:
    print("=" * 60)
    print(f"Q: {question}")
    print()

    # Retrieve relevant chunks
    chunks = retrieve_relevant_chunks(question, model, conn)

    # Get answer from Cohere
    answer = get_answer(question, chunks)

    print(f"A: {answer}")
    print()

conn.close()
