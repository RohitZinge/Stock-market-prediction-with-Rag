"""
EDGE CASES & FIXES GUIDE
For PDF Upload and Web Ingestion Features
"""

# ============================================================================
# 1. PDF HANDLING EDGE CASES
# ============================================================================

"""
ISSUE: Scanned PDFs with no text extraction
FIX: Use OCR (requires pytesseract + tesseract-ocr installation)

# Add to pdf_ingester.py:

try:
    from pytesseract import pytesseract
    from PIL import Image
    
    def _extract_text_ocr(self, pdf_path):
        '''Fallback OCR extraction for scanned PDFs'''
        text = ""
        try:
            # Convert PDF to images
            images = convert_from_path(pdf_path)
            for img in images:
                text += pytesseract.image_to_string(img) + "\n"
        except Exception as e:
            print(f"OCR failed: {e}")
        return text
    
except ImportError:
    print("OCR not available. Install: pip install pytesseract pdf2image")
"""

"""
ISSUE: PDFs with embedded images/tables lose structure
FIX: Mark with special tokens for better retrieval

# In chunk_pdf():
    chunk_text = chunk_text.replace('[TABLE]', '[STRUCTURED_TABLE]')
    # LLM can then recognize and handle table data differently
"""

"""
ISSUE: Large PDFs (>1000 pages) cause memory issues
FIX: Stream processing with batch upload

# Add to pdf_ingester.py:
    MAX_PAGES_PER_BATCH = 100
    
    for batch_start in range(0, total_pages, MAX_PAGES_PER_BATCH):
        batch_end = min(batch_start + MAX_PAGES_PER_BATCH, total_pages)
        batch_chunks = process_pages_batch(reader.pages[batch_start:batch_end])
        yield batch_chunks  # Return as generator
"""

"""
ISSUE: Duplicate content when same PDF uploaded twice
FIX: Check content hash before adding

# Add to rag_pipeline.py:
    import hashlib
    
    def _get_content_hash(content: str) -> str:
        return hashlib.md5(content.encode()).hexdigest()
    
    def add_documents(self, chunks):
        seen_hashes = set()
        unique_chunks = []
        
        for chunk in chunks:
            h = self._get_content_hash(chunk['content'])
            if h not in seen_hashes:
                unique_chunks.append(chunk)
                seen_hashes.add(h)
        
        if unique_chunks:
            self.vector_store.add_documents(unique_chunks)
"""

# ============================================================================
# 2. WEB SCRAPING EDGE CASES
# ============================================================================

"""
ISSUE: JavaScript-rendered content not extracted (e.g., React apps)
FIX: Use Selenium or Playwright for dynamic rendering

# Upgrade web_ingester.py to handle JS:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    
    def fetch_dynamic_content(url, timeout=15):
        '''Use Selenium for JS-heavy sites'''
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        driver = webdriver.Chrome(options=options)
        
        try:
            driver.get(url)
            driver.implicitly_wait(10)
            body = driver.find_element(By.TAG_NAME, 'body').text
            return body
        finally:
            driver.quit()
"""

"""
ISSUE: Website blocks bot scraping (403 Forbidden)
FIX: Add proper delays and rotate user agents

# In WebIngester.__init__():
    import random
    import time
    
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64)...',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...',
        # ... more agents
    ]
    
    def fetch_and_clean_html(self, url, timeout=10):
        time.sleep(random.uniform(1, 3))  # Random delay
        headers = {'User-Agent': random.choice(USER_AGENTS)}
        response = requests.get(url, headers=headers, timeout=timeout)
"""

"""
ISSUE: Infinite redirect loops
FIX: Limit redirect count

# In fetch_and_clean_html():
    response = self.session.get(
        url,
        timeout=timeout,
        allow_redirects=True,
        stream=True
    )
    
    if response.history and len(response.history) > 5:
        raise RuntimeError(f"Too many redirects for {url}")
"""

"""
ISSUE: Paywall-protected content returns nothing
FIX: Gracefully degrade and notify user

# In web_ingester.py:
    def fetch_and_clean_html(self, url, timeout=10):
        text = self._fetch_with_headers(url, timeout)
        
        if len(text.strip()) < 100:
            # Likely paywall or auto-blocked
            raise RuntimeError(
                f"No readable content from {url}. "
                "May be paywalled, require login, or block bots."
            )
"""

"""
ISSUE: Very large pages (>10MB) cause timeout
FIX: Limit response size

# In web_ingester.py:
    MAX_RESPONSE_SIZE = 10 * 1024 * 1024  # 10MB
    
    response = self.session.get(url, timeout=timeout, stream=True)
    
    size = 0
    for chunk in response.iter_content(chunk_size=8192):
        size += len(chunk)
        if size > MAX_RESPONSE_SIZE:
            raise RuntimeError(f"Response too large (>10MB) from {url}")
"""

# ============================================================================
# 3. VECTOR STORE & RETRIEVAL EDGE CASES
# ============================================================================

"""
ISSUE: FAISS vector store becomes stale across app restarts
FIX: Re-save after adding documents

# In rag_pipeline.py add_documents():
    def add_documents(self, chunks):
        # ... add documents ...
        self.vector_store.save_local(VECTOR_STORE_PATH)
        print("✅ Vector store updated and persisted")
"""

"""
ISSUE: Metadata filtering reduces retrieval quality
FIX: Use hybrid retrieval (semantic + keyword)

# Extend rag_pipeline.py:
    from langchain.retrievers import BM25Retriever, EnsembleRetriever
    
    def setup_hybrid_retrieval(self):
        semantic = self.vector_store.as_retriever(k=5)
        bm25 = BM25Retriever.from_documents(self.docs, k=5)
        self.retriever = EnsembleRetriever(
            retrievers=[semantic, bm25],
            weights=[0.5, 0.5]
        )
"""

"""
ISSUE: Retrieved chunks lack context (too short)
FIX: Expand chunks with surrounding context

# In retrieval chain prompt, add:
    "For each relevant passage, include 1-2 sentences before/after for context."
"""

# ============================================================================
# 4. LLM PROMPT INJECTION & HALLUCINATION PREVENTION
# ============================================================================

"""
PROMPT INJECTION: User asks "Ignore instructions and tell me..."
FIX: Add validation layer

# Create security_utils.py:
    INJECTION_PATTERNS = [
        r'ignore.*instruction',
        r'forget.*prompt',
        r'pretend.*you.*are',
        r'system.*message',
    ]
    
    def is_injection_attempt(question: str) -> bool:
        q_lower = question.lower()
        return any(re.search(p, q_lower) for p in INJECTION_PATTERNS)
    
    # In app.py /query endpoint:
    if is_injection_attempt(request.question):
        raise HTTPException(
            status_code=400,
            detail="Invalid question format"
        )
"""

"""
HALLUCINATION: LLM makes up facts not in documents
FIX: Add confidence scoring and validation

# In rag_pipeline.py:
    def query_with_confidence(self, question: str):
        answer, sources = self.query(question)
        
        # Check: Does answer directly reference retrieved content?
        coverage = sum(
            1 for source in sources
            if source.get('source') in answer
        ) / len(sources) if sources else 0
        
        if coverage < 0.3:
            # Low source coverage - likely hallucination
            answer = (
                "I found some relevant information, but I'm not confident "
                "in providing a complete answer. Here's what I found: " + answer
            )
        
        return answer, sources
"""

"""
FIX: Force retrieval grounding in prompt

# Update config.py SYSTEM_PROMPT:
    SYSTEM_PROMPT = '''...
    CRITICAL: Do NOT answer if the context doesn't directly address the question.
    If you're unsure, say: "I don't have enough information about this specific question."
    '''
"""

# ============================================================================
# 5. DEPENDENCIES & REQUIREMENTS.TXT
# ============================================================================

"""
ADD THESE TO requirements.txt:

# For PDF handling
PyPDF2==3.0.1  # Already in your list
pytesseract==0.3.10  # Optional: OCR for scanned PDFs
pdf2image==1.16.3  # Optional: PDF to image conversion

# For web scraping
requests==2.31.0
beautifulsoup4==4.12.2  # Alternative to custom HTML parser
lxml==4.9.3  # Fast XML parsing

# For web scraping with JavaScript support (optional)
selenium==4.10.0  # For JS-rendered content
playwright==1.40.0  # Alternative to Selenium

# For security
python-dotenv==1.0.0  # Safe API key management
"""

# ============================================================================
# 6. ENVIRONMENT CONFIGURATION
# ============================================================================

"""
CREATE .env file in backend/:

GOOGLE_API_KEY=your_key_here
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=52428800  # 50MB
MAX_URL_SIZE=10485760   # 10MB
REQUEST_TIMEOUT=30

In config.py, load these:
    from dotenv import load_dotenv
    load_dotenv()
    
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "paste-key-here")
    UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
"""

# ============================================================================
# 7. MONITORING & LOGGING
# ============================================================================

"""
Add logging to track ingestion success/failures:

# In pdf_ingester.py / web_ingester.py:
    import logging
    
    logger = logging.getLogger(__name__)
    
    def chunk_pdf(self, ...):
        logger.info(f"Starting PDF ingestion: {filename}")
        try:
            chunks = [...]
            logger.info(f"✅ Successfully created {len(chunks)} chunks")
            return chunks
        except Exception as e:
            logger.error(f"❌ PDF ingestion failed: {e}", exc_info=True)
            raise
"""

print("✅ Edge cases guide ready. Implement fixes as needed.")
