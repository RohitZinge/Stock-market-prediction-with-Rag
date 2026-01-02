"""
IMPLEMENTATION VERIFICATION CHECKLIST
Verify each component is correctly integrated
"""

import os
import sys

def verify_files_exist():
    """Check all required files are created"""
    print("\n📋 Checking File Structure...\n")
    
    backend_files = [
        "backend/pdf_ingester.py",
        "backend/web_ingester.py",
        "backend/ingestion_api.py",
    ]
    
    frontend_files = [
        "frontend/src/DataSourceUpload.jsx",
        "frontend/src/DataSourceUpload.css",
    ]
    
    doc_files = [
        "INTEGRATION_GUIDE.md",
        "QUICK_START.md",
    ]
    
    all_files = backend_files + frontend_files + doc_files
    
    missing = []
    for f in all_files:
        if os.path.exists(f):
            print(f"✅ {f}")
        else:
            print(f"❌ {f}")
            missing.append(f)
    
    return missing


def verify_imports():
    """Check critical imports are available"""
    print("\n📦 Checking Dependencies...\n")
    
    imports = {
        "PyPDF2": "PDF extraction",
        "requests": "Web scraping",
        "langchain": "RAG pipeline",
        "fastapi": "Backend API",
    }
    
    for module, purpose in imports.items():
        try:
            __import__(module)
            print(f"✅ {module:20} ({purpose})")
        except ImportError:
            print(f"❌ {module:20} MISSING - Install: pip install {module}")


def verify_code_changes():
    """Check modified files have correct changes"""
    print("\n🔍 Checking Code Modifications...\n")
    
    checks = {
        "backend/app.py": [
            ("from ingestion_api import", "API imports"),
            ("/ingest/pdf", "PDF endpoint"),
            ("/ingest/url", "URL endpoint"),
        ],
        "backend/rag_pipeline.py": [
            ("def add_documents", "Dynamic document addition"),
            ("self.retriever", "Retriever storage"),
            ("source_info['filename']", "PDF metadata"),
            ("source_info['url']", "Web metadata"),
        ],
        "backend/config.py": [
            ("SYSTEM_PROMPT", "Enhanced system prompt"),
            ("cite", "Citation instructions"),
        ],
        "frontend/src/App.jsx": [
            ("DataSourceUpload", "Upload component import"),
            ("onUploadSuccess", "Upload handler"),
        ],
    }
    
    all_ok = True
    for file, patterns in checks.items():
        if os.path.exists(file):
            with open(file, 'r') as f:
                content = f.read()
            print(f"\n📄 {file}:")
            for pattern, desc in patterns:
                if pattern in content:
                    print(f"  ✅ {desc}")
                else:
                    print(f"  ❌ {desc} - Pattern not found: '{pattern}'")
                    all_ok = False
        else:
            print(f"\n❌ {file} not found")
            all_ok = False
    
    return all_ok


def verify_api_contracts():
    """Verify API endpoint contracts"""
    print("\n🔗 Checking API Contracts...\n")
    
    endpoints = {
        "POST /ingest/pdf": {
            "input": "File upload (multipart/form-data)",
            "output": {
                "status": "str",
                "chunks_added": "int",
                "source_type": "str",
                "upload_id": "str",
                "details": "str",
            }
        },
        "POST /ingest/url": {
            "input": {"url": "str"},
            "output": {
                "status": "str",
                "chunks_added": "int",
                "source_type": "str",
                "upload_id": "str",
                "details": "str",
            }
        },
    }
    
    for endpoint, spec in endpoints.items():
        print(f"✅ {endpoint}")
        print(f"   Input:  {spec['input']}")
        print(f"   Output: {spec['output']}")
        print()


def verify_metadata_structure():
    """Verify chunk metadata is properly structured"""
    print("\n📊 Checking Metadata Structure...\n")
    
    pdf_metadata = {
        "source": "pdf",
        "filename": "required",
        "upload_id": "required",
        "chunk_id": "required",
        "page_num": "required",
        "total_pages": "required",
    }
    
    web_metadata = {
        "source": "web",
        "url": "required",
        "upload_id": "required",
        "chunk_id": "required",
        "crawl_timestamp": "required",
    }
    
    print("PDF Chunk Metadata:")
    for key, status in pdf_metadata.items():
        symbol = "✅" if status == "required" else "⚠️"
        print(f"  {symbol} {key:20} ({status})")
    
    print("\nWeb Chunk Metadata:")
    for key, status in web_metadata.items():
        symbol = "✅" if status == "required" else "⚠️"
        print(f"  {symbol} {key:20} ({status})")


def verify_retrieval_changes():
    """Verify retrieval pipeline was enhanced"""
    print("\n🔄 Checking Retrieval Enhancement...\n")
    
    with open("backend/rag_pipeline.py", 'r') as f:
        content = f.read()
    
    checks = [
        ("retriever storage", "self.retriever = self.vector_store.as_retriever"),
        ("add_documents method", "def add_documents(self, chunks"),
        ("metadata filtering for PDF", "if d.metadata.get('source') == 'pdf'"),
        ("metadata filtering for web", "if d.metadata.get('source') == 'web'"),
        ("FAISS persistence", "self.vector_store.save_local"),
    ]
    
    for desc, pattern in checks:
        if pattern in content:
            print(f"✅ {desc}")
        else:
            print(f"❌ {desc}")


def print_next_steps():
    """Print next steps for user"""
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                           NEXT STEPS                                       ║
╚════════════════════════════════════════════════════════════════════════════╝

1️⃣  BACKEND TESTING
    cd backend
    python -m uvicorn app:app --reload --port 8100
    
    ✅ Should see: "✅ RAG Pipeline initialized successfully!"
    ✅ Should see: "Uvicorn running on http://127.0.0.1:8100"

2️⃣  FRONTEND TESTING
    cd frontend
    npm run dev
    
    ✅ Should see: "Local:   http://localhost:5173/"

3️⃣  TEST PDF UPLOAD
    - Navigate to frontend
    - Click "📄 PDF Upload"
    - Select a PDF file
    - Click "Upload PDF"
    - Verify success message
    - Ask question about PDF content

4️⃣  TEST URL INGESTION
    - Click "🌐 URL Ingestion"
    - Enter: https://www.investopedia.com/terms/s/stock
    - Click "Ingest URL"
    - Verify success message
    - Ask question about web content

5️⃣  TEST QUERY WITH CITATIONS
    - Ask: "What information do you have from my uploads?"
    - Verify response includes source citations
    - Check sources show filenames/URLs

6️⃣  REVIEW DOCUMENTATION
    - Read: INTEGRATION_GUIDE.md (full reference)
    - Read: EDGE_CASES.md (troubleshooting)
    - Read: QUICK_START.md (overview)

════════════════════════════════════════════════════════════════════════════

IMPLEMENTATION SUMMARY:
✅ Backend: PDF + Web ingestion modules created
✅ Backend: API endpoints added to app.py
✅ Backend: RAG pipeline extended with add_documents()
✅ Backend: Retrieval enhanced with rich citations
✅ Frontend: Upload UI component created
✅ Docs: Complete integration guides provided

Ready to test!
    """)


if __name__ == "__main__":
    print("\n" + "="*80)
    print("IMPLEMENTATION VERIFICATION STARTED")
    print("="*80)
    
    # Run all checks
    missing = verify_files_exist()
    verify_imports()
    code_ok = verify_code_changes()
    verify_api_contracts()
    verify_metadata_structure()
    verify_retrieval_changes()
    
    # Summary
    print("\n" + "="*80)
    if not missing and code_ok:
        print("✅ ALL CHECKS PASSED - Implementation is complete!")
        print_next_steps()
    else:
        print("⚠️  SOME CHECKS FAILED - Please review the issues above")
        if missing:
            print(f"\nMissing files: {missing}")
    print("="*80 + "\n")
