KB_Bot - Intelligent Knowledge Base Chatbot
==========================================

📋 OVERVIEW
-----------
KB_Bot is an advanced AI-powered chatbot application that provides intelligent answers from your documents and data. Built with Flask, FAISS vector search, and Llama 3 integration, it offers enterprise-grade features including user management, document processing, smart search, and admin controls.

🚀 QUICK START
--------------
1. **Install Dependencies**
   pip install -r requirements.txt

2. **Setup Environment** 
   ./setup_env.sh

3. **Run Application**
   ./run_app.sh
   # OR manually: python chat.py

4. **Access Web Interface**
   Open: http://localhost:5000

5. **Default Admin Login**
   Username: admin
   Password: admin (change immediately!)

🔐 USER AUTHENTICATION & MANAGEMENT
-----------------------------------

**User Roles:**
- **Regular Users**: Can chat, upload documents (if permitted)
- **Administrators**: Full system access + user management

**Login System:**
- Secure password hashing (SHA-256)
- Session-based authentication
- Account activation/deactivation
- Password change functionality

**Admin Dashboard Features:**
- Add new users with role assignment
- Toggle user active/inactive status
- Control upload permissions per user
- Delete inactive users
- Change user passwords
- System-wide document reindexing

💬 CHATBOT FEATURES
------------------

**Intelligent Conversations:**
- Context-aware responses from your knowledge base
- Follow-up question handling with pronoun resolution
- Smart document type filtering (CTRF records, population data, etc.)
- Clean, formatted responses without metadata clutter

**Advanced Search Capabilities:**
- FAISS vector similarity search
- Document type classification and filtering
- Row-level Excel data processing
- PDF, Word, and text document support

**Conversation Features:**
- Session-based chat history
- Clear conversation option
- Real-time response streaming
- Smart context extraction from previous messages

📄 DOCUMENT MANAGEMENT
---------------------

**Supported File Types:**
- PDF documents (.pdf)
- Excel spreadsheets (.xlsx, .xls) 
- Word documents (.docx, .doc)
- Text files (.txt)
- Rich text files (.rtf)

**Upload System:**
- Drag-and-drop file upload
- Duplicate filename protection with auto-versioning
- Content-based duplicate detection
- Real-time upload progress
- Automatic knowledge base reindexing

**Smart Document Classification:**
- CTRF Records: Automatically detects CTRF# entries
- Population Data: Identifies people records with names/birthdays
- Product Data: Recognizes product catalogs with pricing
- PDF Documents: Handles scanned documents with OCR fallback
- Text Documents: Processes general text content
- General Documents: Fallback for other document types

**Document Processing:**
- Row-by-row Excel processing for granular search
- Intelligent text extraction from PDFs
- Content chunking for optimal search performance
- Metadata enrichment with document type classification

🔧 ADMIN SYSTEM CONTROLS
------------------------

**User Management:**
- Real-time user permission toggling
- Upload permission control per user
- Visual permission indicators (✅/❌)
- Bulk user operations
- Account lifecycle management

**System Operations:**
- Complete document reindexing
- FAISS vector database management
- Knowledge base statistics and monitoring
- System health checks
- Error logging and diagnostics

**Security Features:**
- Admin-only access controls
- Session validation
- Permission enforcement at API level
- Self-protection (admins can't disable own access)

📊 KNOWLEDGE BASE ARCHITECTURE
------------------------------

**Vector Search Engine:**
- FAISS (Facebook AI Similarity Search)
- High-performance similarity matching
- Scalable to millions of documents
- Real-time index updates

**Document Processing Pipeline:**
1. File upload and validation
2. Content extraction and parsing
3. Document type classification
4. Text chunking and preprocessing
5. Vector embedding generation
6. FAISS index integration
7. Metadata storage and linking

**Enhanced Metadata System:**
- Document source tracking
- Chunk-level attribution
- Document type classification
- Content previews
- Timestamp tracking

🛠️ INSTALLATION & SETUP
-----------------------

**System Requirements:**
- Python 3.8+
- 4GB+ RAM recommended
- 1GB+ disk space for knowledge base

**Dependencies:**
- Flask (web framework)
- FAISS (vector search)
- OpenPyXL (Excel processing)
- PyPDF2 (PDF handling)
- python-docx (Word documents)
- sentence-transformers (embeddings)
- bcrypt (password security)

**Environment Setup:**
1. Clone repository
2. Create virtual environment: python -m venv .venv
3. Activate environment: source .venv/bin/activate
4. Install dependencies: pip install -r requirements.txt
5. Run setup script: ./setup_env.sh

📈 USAGE GUIDE
--------------

**For Regular Users:**
1. Login with provided credentials
2. Type questions in the chat interface
3. Upload documents using the paperclip icon (if permitted)
4. Ask follow-up questions for deeper insights
5. Use "Clear" to start new conversation topics

**For Administrators:**
1. Access Admin Dashboard from user menu
2. Manage users: add, activate/deactivate, set permissions
3. Control upload access with permission checkboxes
4. Monitor system status and reindex documents as needed
5. Review user activity and system logs

**Document Upload Best Practices:**
- Use descriptive filenames
- Ensure documents are text-searchable
- Upload related documents together
- Verify uploads via admin dashboard
- Regular reindexing for optimal performance

🔍 SEARCH & QUERY FEATURES
--------------------------

**Smart Query Processing:**
- Natural language understanding
- Context preservation across conversations
- Pronoun resolution ("What's his birthday?" after asking about someone)
- Document type filtering based on query context

**Advanced Search Capabilities:**
- Semantic similarity matching
- Exact keyword searches
- Date and number range queries
- Boolean search operators
- Filter by document type or source

**Response Enhancement:**
- Relevant context extraction
- Source attribution
- Confidence scoring
- Suggested follow-up questions

🛡️ SECURITY & PERMISSIONS
-------------------------

**Authentication Security:**
- Secure password hashing
- Session management
- Login attempt monitoring
- Automatic session expiry

**Permission System:**
- Granular upload permissions
- Role-based access control
- API-level permission enforcement
- Admin privilege protection

**Data Security:**
- Local data storage
- No external data transmission
- Secure file handling
- Access logging

📝 CONFIGURATION
----------------

**Key Files:**
- chat.py: Main application server
- user_manager.py: User authentication system
- ingest.py: Document processing engine
- search_utils.py: Search and response logic
- users.json: User database
- faiss_index/: Vector search database
- docs/: Document storage directory

**Customization Options:**
- Modify document classification rules in ingest.py
- Adjust search parameters in search_utils.py
- Customize UI themes in templates/
- Configure upload restrictions in chat.py

🔄 MAINTENANCE & TROUBLESHOOTING
-------------------------------

**Regular Maintenance:**
- Monitor chat_web.log for errors
- Periodic document reindexing
- User permission audits
- Disk space monitoring
- Backup user database and documents

**Common Issues:**
- **Upload Failures**: Check file permissions and disk space
- **Search Issues**: Reindex documents via admin dashboard
- **Login Problems**: Reset password through admin panel
- **Performance**: Monitor FAISS index size and RAM usage

**System Monitoring:**
- Check logs: tail -f chat_web.log
- Monitor index: Check faiss_index/ directory size
- User activity: Review admin dashboard statistics
- System health: Monitor CPU and memory usage

🚀 ADVANCED FEATURES
-------------------

**Smart Document Classification:**
- Automatic content-based categorization
- Custom classification rules
- Document type statistics
- Filtering and search optimization

**Follow-up Query Intelligence:**
- Context-aware conversation flow
- Pronoun and reference resolution
- Person name extraction and tracking
- Smart context propagation

**Enterprise-Grade Upload System:**
- Duplicate detection and prevention
- Automatic file versioning
- Content-based deduplication
- Upload progress tracking

**Admin Analytics:**
- User activity monitoring
- Document usage statistics
- Search query analysis
- System performance metrics

📞 SUPPORT & TROUBLESHOOTING
----------------------------

**Log Files:**
- chat_web.log: Application errors and events
- Check console output for real-time debugging

**Common Solutions:**
- Permission Denied: Check upload permissions in admin dashboard
- Search Not Working: Reindex documents via admin panel
- Login Issues: Use admin account to reset user passwords
- Upload Failures: Verify file format and size limits

**Performance Optimization:**
- Regular document reindexing
- Monitor FAISS index size
- Clean up unused documents
- Restart application periodically

📄 VERSION HISTORY
------------------
- v2.5: Enhanced upload permission system with granular user controls
- v2.4: Smart document classification and follow-up query handling
- v2.3: Advanced FAISS integration with metadata enhancement
- v2.2: Admin dashboard with comprehensive user management
- v2.1: Secure authentication and session management
- v2.0: Complete rewrite with Flask and modern architecture

🤝 SUPPORT
----------
For technical support, feature requests, or bug reports:
- Check troubleshooting section above
- Review log files for error details
- Contact system administrator
- Refer to inline code documentation

💡 TIPS & BEST PRACTICES
-----------------------
- Upload documents with clear, descriptive names
- Ask specific questions for better results
- Use the admin reindex feature after bulk uploads
- Regularly backup users.json and docs/ directory
- Monitor system logs for performance optimization
- Train users on effective query techniques

═══════════════════════════════════════════════════════════════════════════════
© 2025 KB Bot - Intelligent Knowledge Base Chatbot System
Powered by Llama 3, FAISS Vector Search, and Flask Web Framework
═══════════════════════════════════════════════════════════════════════════════
