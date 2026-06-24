import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from ingestion import extract_all_pdfs
from chunking import chunk_all_pages
from embeddings import load_embedding_model, generate_embeddings
from database import get_connection, setup_database, insert_chunks, create_hnsw_index, get_table_count

# Step 1 - Extract
print("Step 1: Extracting PDFs...")
pages_data = extract_all_pdfs("data/pdfs/physics", "physics")

# Step 2 - Chunk
print("Step 2: Chunking pages...")
all_chunks = chunk_all_pages(pages_data)

# Step 3 - Load model and embed
print("Step 3: Generating embeddings...")
model = load_embedding_model()
all_chunks = generate_embeddings(all_chunks, model)

# Step 4 - Connect to database
print("Step 4: Connecting to database...")
conn = get_connection()

# Step 5 - Setup table
print("Step 5: Setting up table...")
setup_database(conn)

# Step 6 - Insert chunks
print("Step 6: Inserting chunks...")
insert_chunks(conn, all_chunks)

# Step 7 - Create index
print("Step 7: Creating HNSW index...")
create_hnsw_index(conn)

# Step 8 - Verify
count = get_table_count(conn)
print(f"\nTotal rows in database: {count}")

conn.close()
print("\nDone! Database is ready.")
