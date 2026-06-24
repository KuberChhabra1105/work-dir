import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from embeddings import load_embedding_model
from database import get_connection
from retrieval import retrieve_relevant_chunks

# Load model and connect
model = load_embedding_model()
conn = get_connection()

# Test question
question = " what consist of long wire wound in the form of a helix where the neighbouring turns are closely spaced?"

print(f"Question: {question}")
print()

results = retrieve_relevant_chunks(question, model, conn)

for i, result in enumerate(results):
    print(f"Result {i+1}")
    print(f"File      : {result['filename']}")
    print(f"Page      : {result['page_number']}")
    print(f"Similarity: {result['similarity']}")
    print(f"Content   : {result['content'][:200]}")
    print()

conn.close()