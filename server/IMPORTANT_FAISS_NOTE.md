# Important Note About FAISS Index

## Current Situation

The existing FAISS index (`med_vector_db/vector_index.faiss`) was built using the `Alibaba-NLP/gte-large-en-v1.5` model from sentence-transformers, which has a different embedding dimension than OpenAI's embeddings.

## What This Means

- **If dimensions match**: The FAISS index will work perfectly with OpenAI embeddings
- **If dimensions don't match**: The code will automatically fall back to a text-based search (less accurate but functional)

## Options

### Option 1: Use as-is (Recommended for quick start)
The code will automatically detect dimension mismatches and use a text-based fallback. The server will work, but search accuracy may be reduced.

### Option 2: Rebuild FAISS Index with OpenAI Embeddings (Best for production)

To rebuild the FAISS index with OpenAI embeddings, you would need to:

1. Create a script to:
   - Read all PDFs from `medical_data/`
   - Chunk the text
   - Generate embeddings using OpenAI's `text-embedding-3-small` API
   - Build a new FAISS index
   - Save the new index and metadata

2. The new index will have 1536 dimensions (OpenAI text-embedding-3-small)

## Current Behavior

The code will:
- Try to load the existing FAISS index
- If successful and dimensions match → use FAISS (fast, accurate)
- If dimensions don't match or index fails → use text-based search (slower, less accurate but functional)

The server will work in both cases, so you can start using it immediately!

