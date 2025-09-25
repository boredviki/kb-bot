import os, sys

# Ensure project path is in sys.path
PROJECT_PATH = "/Users/victoriakintanar/Python Projects/KB_Bot"
sys.path.append(PROJECT_PATH)

from chat import ingest_docs_folder, DOCS_PATH

def main():
    print(f"[INFO] Running ingest_docs_folder() for {DOCS_PATH} (force reindex)")
    # Use a temporary state file to force reindex
    import tempfile
    with tempfile.NamedTemporaryFile() as tmp:
        chunks = ingest_docs_folder(DOCS_PATH, state_file=tmp.name)
    print(f"[INFO] Reindex complete. {chunks} chunks processed.")

if __name__ == "__main__":
    main()