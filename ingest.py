# ingest.py
from sentence_transformers import SentenceTransformer
from pathlib import Path
import faiss, numpy as np
from tqdm import tqdm
import pickle, os
from PyPDF2 import PdfReader

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"  # fast, lightweight

def text_from_pdf(path):
    reader = PdfReader(path)
    return "\n".join([p.extract_text() or "" for p in reader.pages])

def chunk_text(text, chunk_size=800, overlap=100):
    tokens = text.split()
    i, chunks = 0, []
    while i < len(tokens):
        chunks.append(" ".join(tokens[i:i+chunk_size]))
        i += chunk_size - overlap
    return chunks

def load_documents(folder="docs"):
    import openpyxl
    docs = []
    for p in Path(folder).glob("**/*"):
        if p.is_file():
            if p.suffix.lower() == ".pdf":
                text = text_from_pdf(p)
                docs.append((str(p), text))
            elif p.suffix.lower() in (".xlsx", ".xls"):
                wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
                for ws_idx, ws in enumerate(wb.worksheets):
                    rows = list(ws.iter_rows(values_only=True))
                    if not rows:
                        continue
                    headers = [str(cell) if cell else '' for cell in rows[0]]
                    worksheet_name = ws.title or f"Sheet{ws_idx + 1}"
                    
                    # Add document type classification for Excel
                    doc_type = "excel_data"
                    if any(header.lower() in ['ctrf', 'ctrf#', 'status'] for header in headers):
                        doc_type = "ctrf_records"
                    elif any(header.lower() in ['name', 'nickname', 'birthday'] for header in headers):
                        doc_type = "population_data"
                    elif any(header.lower() in ['product', 'price', 'category'] for header in headers):
                        doc_type = "product_data"
                    
                    for row_idx, row in enumerate(rows[1:], 1):
                        row_dict = {headers[i]: str(cell) if cell else '' for i, cell in enumerate(row)}
                        
                        # Clean and standardize CTRF# values
                        for header in headers:
                            if 'ctrf' in header.lower():
                                ctrf_val = row_dict.get(header, '').replace(' ', '').upper()
                                if ctrf_val and not ctrf_val.startswith('CTRF#') and ctrf_val:
                                    ctrf_val = f"CTRF#{ctrf_val}"
                                row_dict[header] = ctrf_val
                        
                        # Create enhanced chunk with metadata
                        chunk = ' | '.join([f"{k}: {v}" for k, v in row_dict.items() if v])
                        
                        # Add metadata markers for better search
                        metadata_chunk = f"[Document: {p.name}] [Sheet: {worksheet_name}] [Row: {row_idx}] [Type: {doc_type}] {chunk}"
                        
                        # Add each row as a separate document entry
                        docs.append((str(p), metadata_chunk))
            else:
                text = p.read_text(encoding="utf-8", errors="ignore")
                docs.append((str(p), text))
    return docs

def build_faiss_index(docs, out_path="faiss_index"):
    model = SentenceTransformer(MODEL_NAME)
    all_chunks, metadata = [], []
    for path, text in docs:
        chunks = chunk_text(text)
        for i, ch in enumerate(chunks):
            all_chunks.append(ch)
            
            # Classify document type based on content and filename
            doc_type = classify_document_type(text, path)
            
            metadata.append({
                "source": path, 
                "chunk": i, 
                "text": ch[:500],
                "document_type": doc_type
            })
    embeddings = model.encode(
        list(tqdm(all_chunks, desc="Embedding")), show_progress_bar=False, convert_to_numpy=True
    )
    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)

    os.makedirs(out_path, exist_ok=True)
    faiss.write_index(index, os.path.join(out_path, "index.faiss"))
    with open(os.path.join(out_path, "metadata.pkl"), "wb") as f:
        pickle.dump(metadata, f)

    print(f"Saved index with {len(all_chunks)} chunks to {out_path}")

def classify_document_type(text, filename):
    """Classify document type based on content and filename"""
    text_lower = text.lower()
    filename_lower = os.path.basename(filename).lower()
    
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

if __name__ == "__main__":
    docs = load_documents("docs")
    build_faiss_index(docs)