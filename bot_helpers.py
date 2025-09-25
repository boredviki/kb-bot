import os, pickle, faiss
from datetime import datetime

def load_index(index_dir="faiss_index"):
    index = faiss.read_index(os.path.join(index_dir, "index.faiss"))
    with open(os.path.join(index_dir, "metadata.pkl"), "rb") as f:
        metadata = pickle.load(f)
    return index, metadata

def retrieve(index, metadata, query, top_k=3):
    from sentence_transformers import SentenceTransformer, CrossEncoder
    model = SentenceTransformer("all-MiniLM-L6-v2")
    cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    q_emb = model.encode([query], convert_to_numpy=True)
    _, I = index.search(q_emb, top_k*2)  # overfetch
    candidates = [metadata[i] for i in I[0] if i < len(metadata)]

    # Rerank with cross-encoder
    pairs = [[query, c["text"]] for c in candidates]
    scores = cross_encoder.predict(pairs)
    ranked = [c for _, c in sorted(zip(scores, candidates), key=lambda x: -x[0])]

    # Debug output: print top retrieved chunks
    print(f"[DEBUG] Query: {query}")
    for idx, c in enumerate(ranked[:top_k]):
        print(f"[DEBUG] Top {idx+1} chunk: source={c.get('source','?')}, chunk={c.get('chunk','?')}, text={c['text'][:200]}")

    return ranked[:top_k]

def log_interaction(logfile, question, sources, answer):
    with open(logfile, "a") as f:
        f.write(f"\n--- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        f.write(f"Q: {question}\n\n")
        f.write("[Retrieved Sources]\n")
        for h in sources:
            snippet = h['text'][:200].replace("\n", " ")
            f.write(f"- {h['source']} (chunk {h['chunk']}) → {snippet}...\n")
        f.write(f"\nAnswer: {answer}\n")
