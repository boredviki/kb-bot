import os

def reset_index():
    """Delete FAISS index and metadata files."""
    faiss_dir = os.path.join(os.path.dirname(__file__), 'faiss_index')
    files_to_delete = ['index.faiss', 'metadata.pkl']
    deleted = []
    for fname in files_to_delete:
        fpath = os.path.join(faiss_dir, fname)
        if os.path.exists(fpath):
            os.remove(fpath)
            deleted.append(fname)
    if deleted:
        print(f"Deleted: {', '.join(deleted)}")
    else:
        print("No FAISS index files found to delete.")

if __name__ == "__main__":
    reset_index()
