# --- Flask routes ---
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

def parse_pdf(path, ocr_fallback=True):
    """Extract text from PDF, with OCR fallback if needed."""
    text = ""

    # --- First try PyPDF2 ---
    from PyPDF2 import PdfReader
    try:
        with open(path, "rb") as f:
            reader = PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"[WARN] PyPDF2 failed: {e}")

    # --- If no text found and OCR is enabled ---
    if not text.strip() and ocr_fallback:
        print("[INFO] Falling back to OCR via pytesseract...")
        try:
            images = convert_from_path(path, dpi=300)
            ocr_texts = []
            for i, img in enumerate(images):
                # Convert PIL image to grayscale for better OCR
                gray = img.convert("L")
                page_text = pytesseract.image_to_string(gray, lang="eng")
                ocr_texts.append(page_text)
            text = "\n".join(ocr_texts)
        except Exception as e:
            print(f"[ERROR] OCR fallback failed: {e}")
            return ""

    return text.strip()
# --- Imports and app init ---
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.utils import secure_filename
import tempfile
import PyPDF2
import openpyxl
import docx
import os
import pickle
import faiss
from search_utils import extract_row_details, extract_row_details_with_context, smart_search_filter, get_document_type_summary
import numpy as np
from datetime import datetime
import hashlib

def get_file_hash(file_path):
    """Calculate MD5 hash of a file for duplicate detection"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def find_duplicate_content(file_path, docs_dir):
    """Check if a file with identical content already exists"""
    if not os.path.exists(file_path):
        return None
    
    new_file_hash = get_file_hash(file_path)
    
    for existing_file in os.listdir(docs_dir):
        existing_path = os.path.join(docs_dir, existing_file)
        if os.path.isfile(existing_path) and existing_path != file_path:
            try:
                if get_file_hash(existing_path) == new_file_hash:
                    return existing_file
            except:
                continue  # Skip files that can't be read
    return None

# --- Bulk ingestion function ---
DOCS_PATH = "/Users/victoriakintanar/Python Projects/KB_Bot/docs"
DOCS_INDEX_STATE = "docs_index.pkl"

from llama_wrappers import ask_llama, ask_llama_local
from user_manager import UserManager

app = Flask(__name__)
app.secret_key = 'replace_this_with_a_secure_key'
user_manager = UserManager()
# --- Flask routes ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if user_manager.authenticate(username, password):
            session["username"] = username
            if user_manager.is_admin(username):
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("chat_page"))
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")

from flask import flash

# Admin dashboard with user management
@app.route("/admin/dashboard")
def admin_dashboard():
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    users = user_manager.get_all_users()
    return render_template("admin_dashboard.html", users=users)

# Deactivate user
@app.route("/admin/deactivate/<username>", methods=["POST"])
def admin_deactivate_user(username):
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    if username != session["username"]:  # Prevent self-deactivation
        user_manager.deactivate_user(username)
        flash(f"User '{username}' deactivated.", "info")
    return redirect(url_for("admin_dashboard"))

# Activate user
@app.route("/admin/activate/<username>", methods=["POST"])
def admin_activate_user(username):
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    user_manager.activate_user(username)
    flash(f"User '{username}' activated.", "info")
    return redirect(url_for("admin_dashboard"))

# Delete user (only if deactivated)
@app.route("/admin/delete/<username>", methods=["POST"])
def admin_delete_user(username):
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    if username != session["username"]:  # Prevent self-deletion
        user_manager.delete_user(username)
        flash(f"User '{username}' deleted.", "info")
    return redirect(url_for("admin_dashboard"))

@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("login"))


# Admin: Add user (modal form POST only)
@app.route("/admin/add_user", methods=["POST"])
def admin_add_user():
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    new_user = request.form["username"]
    new_pass = request.form["password"]
    is_admin = bool(request.form.get("is_admin"))
    try:
        user_manager.add_user(new_user, new_pass, is_admin)
        flash(f"User '{new_user}' added successfully!", "success")
    except Exception as e:
        flash(str(e), "danger")
    return redirect(url_for("admin_dashboard"))

# Admin: Reindex documents
@app.route("/admin/reindex_docs", methods=["POST"])
def admin_reindex_docs():
    """Admin route to reindex all documents"""
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    
    try:
        from ingest import load_documents, build_faiss_index
        
        # Load all documents from docs folder
        docs = load_documents("docs")
        
        # Rebuild the index with enhanced metadata
        build_faiss_index(docs)
        
        flash(f"Successfully reindexed {len(docs)} documents with enhanced metadata!", "success")
    except Exception as e:
        flash(f"Reindexing failed: {str(e)}", "danger")
    
    return redirect(url_for("admin_dashboard"))

# Admin: Toggle upload permission
@app.route("/admin/toggle_upload/<username>", methods=["POST"])
def admin_toggle_upload(username):
    """Admin route to toggle upload permission for a user"""
    if "username" not in session or not user_manager.is_admin(session["username"]):
        return redirect(url_for("login"))
    
    try:
        # Get current permission status
        current_permission = user_manager.can_upload(username)
        # Toggle the permission
        user_manager.set_upload_permission(username, not current_permission)
        
        permission_status = "enabled" if not current_permission else "disabled"
        flash(f"Upload permission {permission_status} for user '{username}'", "success")
    except Exception as e:
        flash(f"Failed to update upload permission: {str(e)}", "danger")
    
    return redirect(url_for("admin_dashboard"))



# User: Change password (GET for form, POST for submit)
@app.route("/change_password", methods=["GET", "POST"])
def change_password():
    if "username" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        old_pass = request.form["old_password"]
        new_pass = request.form["new_password"]
        # Support AJAX for chat modal
        is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.form.get("ajax") == "1"
        if not user_manager.authenticate(session["username"], old_pass):
            if is_ajax:
                return jsonify({"success": False, "error": "Old password incorrect"})
            return render_template("change_password.html", error="Old password incorrect")
        else:
            user_manager.change_password(session["username"], new_pass)
            if is_ajax:
                return jsonify({"success": True})
            return render_template("change_password.html", success=True)
    return render_template("change_password.html")

# --- Clear chat history route ---
@app.route("/api/clear_chat", methods=["POST"])
def api_clear_chat():
    try:
        log_path = "chat_web.log"
        if os.path.exists(log_path):
            with open(log_path, "w") as f:
                f.write("")
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
# --- File upload route ---
@app.route("/api/upload", methods=["POST"])
def api_upload():
    # Check if user is logged in
    if "username" not in session:
        return jsonify({"success": False, "error": "User not authenticated"})
    
    # Check if user has upload permission
    if not user_manager.can_upload(session["username"]):
        return jsonify({"success": False, "error": "Upload permission denied"})
    
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file part"})
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "No selected file"})
    
    original_filename = secure_filename(file.filename)
    ext = original_filename.rsplit('.', 1)[-1].lower()

    docs_dir = os.path.join(os.path.dirname(__file__), 'docs')
    os.makedirs(docs_dir, exist_ok=True)
    
    # Handle duplicate filenames by creating unique names
    filename = original_filename
    dest_path = os.path.join(docs_dir, filename)
    counter = 1
    
    while os.path.exists(dest_path):
        # Extract name and extension
        name_part = original_filename.rsplit('.', 1)[0] if '.' in original_filename else original_filename
        ext_part = f".{original_filename.rsplit('.', 1)[1]}" if '.' in original_filename else ""
        
        # Create new filename with counter
        filename = f"{name_part}_{counter}{ext_part}"
        dest_path = os.path.join(docs_dir, filename)
        counter += 1
    
    file.save(dest_path)
    tmp_path = dest_path
    
    # Check for duplicate content
    duplicate_file = find_duplicate_content(dest_path, docs_dir)
    upload_message = f"File uploaded as '{filename}'"
    if duplicate_file and duplicate_file != filename:
        upload_message += f" (Note: Identical content found in '{duplicate_file}')"

    try:
        # Extract text by file type
        if ext == 'txt':
            with open(tmp_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        elif ext == 'pdf':
            from parsers import parse_pdf
            text = parse_pdf(tmp_path, ocr_fallback=True)
        elif ext in ('xlsx', 'xls'):
            import openpyxl
            wb = openpyxl.load_workbook(tmp_path, read_only=True, data_only=True)
            all_rows = []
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
                    metadata_chunk = f"[Document: {filename}] [Sheet: {worksheet_name}] [Row: {row_idx}] [Type: {doc_type}] {chunk}"
                    all_rows.append(metadata_chunk)
            
            # Process each row separately for better indexing
            from ingestion_utils import add_to_index
            total_chunks = 0
            for row_text in all_rows:
                chunks_added = add_to_index(row_text, filename)
                total_chunks += chunks_added
            return jsonify({"success": True, "message": f"{upload_message} and ingested! {total_chunks} chunks added."})
            
        elif ext in ('docx',):
            import docx
            doc = docx.Document(tmp_path)
            text = '\n'.join([p.text for p in doc.paragraphs])
        else:
            return jsonify({"success": False, "error": "Unsupported file type."})

        # Ingest the uploaded file directly into the index
        from ingestion_utils import add_to_index
        chunks_added = add_to_index(text, filename)
        return jsonify({"success": True, "message": f"{upload_message} and ingested! {chunks_added} chunks added."})
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        # Try to log variable info if possible
        error_info = {
            "error": str(e),
            "traceback": tb,
            "filename": filename,
            "ext": ext,
            "tmp_path": tmp_path,
        }
        # If text variable exists, add its type and length
        if 'text' in locals():
            error_info["text_type"] = str(type(text))
            try:
                error_info["text_len"] = len(text)
            except Exception:
                pass
        return jsonify({"success": False, "error": error_info})

    # Do not delete the uploaded file so it remains in docs/

# --- Enhanced reindexing endpoint ---
@app.route("/api/reindex", methods=["POST"])
def api_reindex():
    """Reindex all documents in the docs folder with enhanced metadata"""
    try:
        from ingest import load_documents, build_faiss_index
        
        # Load all documents from docs folder
        docs = load_documents("docs")
        
        # Rebuild the index with enhanced metadata
        build_faiss_index(docs)
        
        return jsonify({
            "success": True, 
            "message": f"Successfully reindexed {len(docs)} documents with enhanced metadata"
        })
    except Exception as e:
        import traceback
        return jsonify({
            "success": False, 
            "error": str(e),
            "traceback": traceback.format_exc()
        })

# --- Document type summary endpoint ---
@app.route("/api/doc_types", methods=["GET"])
def api_doc_types():
    """Get summary of available document types in the knowledge base"""
    try:
        _, metadata = load_index()
        summary = get_document_type_summary(metadata)
        return jsonify({"success": True, "summary": summary})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# --- List uploaded files endpoint ---
@app.route("/api/files", methods=["GET"])
def api_list_files():
    """Get list of files in the docs folder with metadata"""
    try:
        docs_dir = os.path.join(os.path.dirname(__file__), 'docs')
        files_info = []
        
        for filename in os.listdir(docs_dir):
            file_path = os.path.join(docs_dir, filename)
            if os.path.isfile(file_path) and not filename.startswith('.'):
                try:
                    stat = os.stat(file_path)
                    files_info.append({
                        "filename": filename,
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "extension": filename.rsplit('.', 1)[1].lower() if '.' in filename else 'none'
                    })
                except Exception:
                    continue
        
        # Sort by modification time (newest first)
        files_info.sort(key=lambda x: x["modified"], reverse=True)
        
        return jsonify({
            "success": True, 
            "files": files_info,
            "count": len(files_info)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
## (removed duplicate Flask import and app init)
def get_bot_answer(q, previous_context=None, local=True, top_k=3):
    if previous_context is None:
        previous_context = {}
    
    # Load index + metadata (ensure available for fallback and semantic search)
    index, metadata = load_index()
    
    # Fallback: Use extract_row_details from search_utils with context
    answer, new_context = extract_row_details_with_context(q, metadata, previous_context)
    if answer:
        log_interaction("chat_web.log", q, [], answer)
        return answer, new_context
    
    # If no direct answer found, use semantic search
    # Load index + metadata
    index, metadata = load_index()

    # Retrieve top chunks
    hits = retrieve(index, metadata, q, top_k=top_k)

    # Build context with citations
    context_blocks = []
    for h in hits:
        snippet = h["text"][:300].replace("\n", " ")
        source = h.get("source", "Unknown")
        chunk_id = h.get("chunk", "?")
        context_blocks.append(f"[{source} | chunk {chunk_id}] {snippet}")

    context_text = "\n\n".join(context_blocks)

    # Prompt with explicit instruction to cite sources
    prompt = f"""
You are an AI assistant. Use the provided context to answer the question.
If relevant, cite the sources in parentheses like (Source: filename).

Context:
{context_text}

Question: {q}
Answer:
"""

    # Always use local llama (can toggle with local param if needed)
    ans = ask_llama_local(prompt)

    # Do not append sources summary to the answer
    final_answer = ans.strip()

    # Log interaction
    log_interaction("chat_web.log", q, hits, final_answer)

    # Return answer and empty context (since semantic search doesn't track specific entities)
    return final_answer, {}

# --- Flask routes ---
@app.route("/")
def chat_page():
    if "username" not in session:
        return redirect(url_for("login"))
    
    username = session["username"]
    upload_allowed = user_manager.can_upload(username)
    
    return render_template("chat.html", username=username, upload_allowed=upload_allowed)

@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json()
    q = data.get("message", "")
    if not q:
        return jsonify({"reply": "Please enter a message."})
    
    # Get previous context from session
    previous_context = session.get("chat_context", {})
    
    # Get bot answer with context
    ans, new_context = get_bot_answer(q, previous_context)
    
    # Update session with new context
    session["chat_context"] = new_context
    
    return jsonify({"reply": ans})
import os
import pickle
import faiss
import numpy as np
from datetime import datetime
from llama_wrappers import ask_llama, ask_llama_local

def ingest_docs_folder(folder=DOCS_PATH, state_file=DOCS_INDEX_STATE):
    import openpyxl, docx
    from ingestion_utils import add_to_index
    from parsers import parse_pdf
    supported_exts = {"txt", "pdf", "docx", "xlsx", "xls"}

    # Load previous state (if any)
    if os.path.exists(state_file):
        try:
            with open(state_file, "rb") as f:
                # If file is empty, fallback to empty dict
                if os.path.getsize(state_file) == 0:
                    state = {}
                else:
                    state = pickle.load(f)
        except EOFError:
            state = {}
    else:
        state = {}

    updated_state = dict(state)
    total_chunks = 0
    skipped_files = 0

    for fname in os.listdir(folder):
        ext = fname.rsplit(".", 1)[-1].lower()
        if ext not in supported_exts:
            continue

        path = os.path.join(folder, fname)
        last_mod = os.path.getmtime(path)

        # Skip if file unchanged
        if fname in state and state[fname]["last_mod"] == last_mod:
            skipped_files += 1
            continue

        try:
            # --- Extract text by file type ---
            if ext == "txt":
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()

            elif ext == "pdf":
                text = parse_pdf(path, ocr_fallback=True)

            elif ext in ("xlsx", "xls"):
                wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
                text = ""
                for ws in wb.worksheets:
                    rows = list(ws.iter_rows(values_only=True))
                    if not rows:
                        continue
                    headers = [str(cell) if cell else '' for cell in rows[0]]
                    for row in rows[1:]:
                        row_dict = {headers[i]: str(cell) if cell else '' for i, cell in enumerate(row)}
                        # Normalize CTRF# value
                        ctrf_val = row_dict.get('CTRF#', '').replace(' ', '').upper()
                        if ctrf_val and not ctrf_val.startswith('CTRF#') and ctrf_val:
                            ctrf_val = f"CTRF#{ctrf_val}"
                        row_dict['CTRF#'] = ctrf_val
                        chunk = ' | '.join([f"{k}: {v}" for k, v in row_dict.items()])
                        text += chunk + '\n'

            elif ext == "docx":
                doc = docx.Document(path)
                text = "\n".join([p.text for p in doc.paragraphs])

            else:
                continue

            # --- Index text ---
            chunks = add_to_index(text, fname)
            total_chunks += chunks

            updated_state[fname] = {
                "last_mod": last_mod,
                "chunks": chunks,
                "ingested_at": datetime.now().isoformat(),
            }
            print(f"[INFO] Ingested {fname}, chunks={chunks}")

        except Exception as e:
            print(f"[ERROR] Failed to ingest {fname}: {e}")

    # Save updated state
    with open(state_file, "wb") as f:
        pickle.dump(updated_state, f)

    print(f"[INFO] Skipped {skipped_files} unchanged files")
    return total_chunks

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

    return ranked[:top_k]

def make_logfile():
    """Create a unique log file for this chat session"""
    os.makedirs("chat_logs", exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return os.path.join("chat_logs", f"chat_history_{timestamp}.log")

def log_interaction(logfile, question, sources, answer):
    """Append one Q&A to the session log"""
    with open(logfile, "a") as f:
        f.write(f"\n--- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        f.write(f"Q: {question}\n\n")
        f.write("[Retrieved Sources]\n")
        for h in sources:
            snippet = h['text'][:200].replace("\n", " ")
            f.write(f"- {h['source']} (chunk {h['chunk']}) → {snippet}...\n")
        f.write(f"\nAnswer: {answer}\n")


if __name__ == "__main__":
    os.makedirs(DOCS_PATH, exist_ok=True)
    print(f"[INFO] Preloading documents from {DOCS_PATH} ...")
    chunks = ingest_docs_folder(DOCS_PATH)
    print(f"[INFO] Preloaded {chunks} chunks from {DOCS_PATH}")
    app.run(debug=True)