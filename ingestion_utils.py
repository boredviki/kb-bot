import os
import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer

INDEX_DIR = "faiss_index"
EMBED_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

# Initialize embedding model globally (avoid reloading every call)
model = SentenceTransformer(EMBED_MODEL)

def ensure_index():
    """Load FAISS index + metadata, or create new ones if not exist"""
    os.makedirs(INDEX_DIR, exist_ok=True)
    index_path = os.path.join(INDEX_DIR, "index.faiss")
    meta_path = os.path.join(INDEX_DIR, "metadata.pkl")

    if os.path.exists(index_path) and os.path.exists(meta_path):
        index = faiss.read_index(index_path)
        with open(meta_path, "rb") as f:
            metadata = pickle.load(f)
    else:
        index = faiss.IndexFlatL2(model.get_sentence_embedding_dimension())
        metadata = []
    return index, metadata

def save_index(index, metadata):
    """Persist FAISS index + metadata"""
    faiss.write_index(index, os.path.join(INDEX_DIR, "index.faiss"))
    with open(os.path.join(INDEX_DIR, "metadata.pkl"), "wb") as f:
        pickle.dump(metadata, f)

def chunk_text(text, filename, doc_type="general_document"):
    """Split text into overlapping chunks with enhanced metadata"""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + CHUNK_SIZE, len(words))
        chunk = " ".join(words[start:end])
        chunks.append({
            "text": chunk,
            "source": filename,
            "chunk": len(chunks),
            "doc_type": doc_type,
            "word_start": start,
            "word_end": end,
        })
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks

def add_to_index(text, filename):
    """Chunk text, embed, and append to FAISS index with enhanced metadata"""
    index, metadata = ensure_index()
    
    # Determine document type for smart indexing
    doc_type = classify_document_type(text, filename)
    
    # If this is an Excel file, chunk by row (already labeled)
    if filename.lower().endswith(('.xlsx', '.xls')):
        lines = text.strip().split('\n')
        chunks = []
        for i, line in enumerate(lines):
            # Extract metadata from the enhanced chunk format
            if line.startswith('[Document:'):
                chunks.append({
                    "text": line,
                    "source": filename,
                    "chunk": i,
                    "doc_type": doc_type,
                    "line_number": i + 1,
                })
            else:
                chunks.append({
                    "text": line,
                    "source": filename,
                    "chunk": i,
                    "doc_type": doc_type,
                })
    else:
        chunks = chunk_text(text, filename, doc_type)

    # Embed new chunks
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, convert_to_numpy=True)

    # Add to FAISS
    index.add(embeddings)
    metadata.extend(chunks)

    # Save back
    save_index(index, metadata)

    return len(chunks)

def classify_document_type(text, filename):
    """Classify document type based on content and filename"""
    text_lower = text.lower()
    filename_lower = filename.lower()
    
    # Check for CTRF records
    if 'ctrf#' in text_lower or 'status:' in text_lower:
        return "ctrf_records"
    
    # Check for population data
    if any(term in text_lower for term in ['nickname:', 'birthday:', 'name:']):
        return "population_data"
    
    # Check for product information
    if any(term in text_lower for term in ['product:', 'price:', 'category:']):
        return "product_data"
    
    # Check by filename patterns
    if any(pattern in filename_lower for pattern in ['ctrf', 'status', 'review']):
        return "ctrf_records"
    elif any(pattern in filename_lower for pattern in ['population', 'people', 'staff']):
        return "population_data"
    elif any(pattern in filename_lower for pattern in ['product', 'inventory', 'catalog']):
        return "product_data"
    elif filename_lower.endswith('.pdf'):
        return "pdf_document"
    elif filename_lower.endswith(('.doc', '.docx')):
        return "word_document"
    elif filename_lower.endswith('.txt'):
        return "text_document"
    
    return "general_document"
