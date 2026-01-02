# 📋 PDF + Web Ingestion Integration Checklist

## ✅ Backend Implementation Status

### Core Files Created
- [x] `pdf_ingester.py` - PDF extraction & chunking
- [x] `web_ingester.py` - Web scraping & cleaning
- [x] `ingestion_api.py` - API endpoint definitions
- [x] `EDGE_CASES.md` - Edge case handling guide

### Core Files Modified
- [x] `rag_pipeline.py` - Added `add_documents()` method & retriever storage
- [x] `config.py` - Enhanced system prompt with citation instructions
- [x] `app.py` - Integrated `/ingest/pdf` and `/ingest/url` endpoints

### Dependencies Check
```bash
# Verify these are in requirements.txt:
pip list | grep -E "PyPDF2|requests|langchain"
```

Current stack:
- `PyPDF2==3.0.1` ✓ (already installed)
- `requests==2.31.0` ✓ (for web scraping)
- `langchain==0.1.0` ✓ (already installed)

---

## ✅ Frontend Implementation Status

### Components Created
- [x] `DataSourceUpload.jsx` - Upload UI component
- [x] `DataSourceUpload.css` - Styling

### Components Modified
- [x] `App.jsx` - Integrated `<DataSourceUpload />` component

---

## 🚀 Testing Checklist

### Backend Tests
```bash
# 1. Test PDF upload endpoint
curl -X POST \
  -F "file=@sample.pdf" \
  http://localhost:8100/ingest/pdf

# Expected response:
# {"status":"success","chunks_added":15,"source_type":"pdf","upload_id":"abc123","details":"..."}

# 2. Test URL ingestion endpoint
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.investopedia.com/terms/s/stock"}' \
  http://localhost:8100/ingest/url

# Expected response:
# {"status":"success","chunks_added":8,"source_type":"web","upload_id":"def456","details":"..."}

# 3. Test query with new sources
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"question":"What information did you find from my uploaded PDF?"}' \
  http://localhost:8100/query
```

### Frontend Tests
1. Navigate to frontend UI
2. Click "📄 PDF Upload" tab
3. Upload a sample PDF file
4. Verify success message appears
5. Click "🌐 URL Ingestion" tab
6. Enter a URL (e.g., https://www.investopedia.com)
7. Verify chunks are added
8. Ask a question about uploaded content
9. Verify sources are cited in response

---

## 📝 Response Format Example

### Query Response with Citations
```json
{
  "answer": "Based on the documents you provided, a stock split is... [answer text]",
  "sources": [
    {
      "source": "pdf",
      "filename": "stock_basics.pdf",
      "page_num": 5,
      "chunk_id": 12,
      "upload_id": "abc123"
    },
    {
      "source": "web",
      "url": "https://www.investopedia.com/terms",
      "chunk_id": 3,
      "crawl_timestamp": "2025-12-22T10:30:00"
    }
  ],
  "status": "success"
}
```

---

## 🔍 Retrieval Filtering Logic (Optional Enhancement)

To allow users to filter which sources to query:

```javascript
// Frontend: Add filter buttons
<button onClick={() => queryWithFilter('pdf')}>📄 PDF Only</button>
<button onClick={() => queryWithFilter('web')}>🌐 Web Only</button>
<button onClick={() => queryWithFilter('all')}>📚 All Sources</button>

// Backend: Add to /query endpoint
@app.post("/query")
async def query_rag(request: QueryRequest, source_filter: str = "all"):
    pipeline = get_rag_pipeline()
    
    if source_filter == "pdf":
        # Only retrieve from PDF chunks
        filtered_results = [r for r in results if r.metadata['source'] == 'pdf']
    elif source_filter == "web":
        filtered_results = [r for r in results if r.metadata['source'] == 'web']
    else:
        filtered_results = results
    
    return {
        "answer": answer,
        "sources": sources,
        "status": "success"
    }
```

---

## 🛡️ Security Best Practices

1. **API Key**: Keep `GOOGLE_API_KEY` in `.env` file
   ```bash
   # .env (add to .gitignore)
   GOOGLE_API_KEY=your_key_here
   ```

2. **File Upload Limits**: Add validation
   ```python
   MAX_PDF_SIZE = 50 * 1024 * 1024  # 50MB
   MAX_UPLOAD_FILES = 10  # Per session
   ```

3. **URL Validation**: Prevent SSRF attacks
   ```python
   from urllib.parse import urlparse
   
   BLOCKED_DOMAINS = ['localhost', '127.0.0.1', '0.0.0.0']
   
   def validate_url(url):
       parsed = urlparse(url)
       if parsed.netloc in BLOCKED_DOMAINS:
           raise ValueError("Internal URLs not allowed")
   ```

4. **Prompt Injection**: See `EDGE_CASES.md` for validation patterns

---

## 📦 Optional Enhancements

### 1. PDF Upload Progress Tracking
```javascript
// Frontend: Show upload progress
const handleFileChange = (event) => {
  const file = event.target.files[0];
  const xhr = new XMLHttpRequest();
  
  xhr.upload.addEventListener('progress', (e) => {
    const percent = (e.loaded / e.total) * 100;
    setUploadProgress(percent);
  });
};
```

### 2. Batch URL Ingestion
```python
# Allow users to submit multiple URLs at once
@app.post("/ingest/urls")
async def ingest_multiple_urls(request: List[URLIngestionRequest]):
    results = []
    for url_req in request:
        chunks = chunk_web_url(url_req.url, str(uuid.uuid4())[:8])
        pipeline.add_documents(chunks)
        results.append({"url": url_req.url, "status": "success"})
    return results
```

### 3. Metadata Search UI
```javascript
// Allow filtering by source in frontend
<FilterPanel>
  <Checkbox label="Knowledge Base" value="builtin" />
  <Checkbox label="My PDFs" value="pdf" />
  <Checkbox label="Web Sources" value="web" />
</FilterPanel>
```

### 4. Citation Copy-to-Clipboard
```javascript
// Let users copy citations
<SourceBadge onClick={() => navigator.clipboard.writeText(citation)}>
  {source.filename || source.url}
</SourceBadge>
```

---

## 🚨 Troubleshooting

### Issue: PDF shows "No extractable text found"
**Solution**: The PDF is likely a scan without OCR. Install pytesseract:
```bash
pip install pytesseract pdf2image
# On Windows: Download tesseract from https://github.com/UB-Mannheim/tesseract/wiki
```

### Issue: URL ingestion returns empty content
**Solution**: Website may block bots. Try:
1. Change User-Agent in `web_ingester.py`
2. Add delays between requests
3. Switch to Selenium for JS-rendered sites

### Issue: Vector store not persisting across restarts
**Solution**: Ensure `add_documents()` calls `self.vector_store.save_local()`

### Issue: Duplicate content in vector store
**Solution**: See "ISSUE: Duplicate content" in `EDGE_CASES.md`

---

## 📚 Next Steps

1. **Test locally**:
   ```bash
   cd backend
   python -m uvicorn app:app --reload --port 8100
   
   # In another terminal:
   cd frontend
   npm run dev
   ```

2. **Deploy considerations**:
   - Use cloud storage (S3/GCS) instead of local `/uploads`
   - Implement async task queues for large ingestions
   - Add database to track ingestion history
   - Set up monitoring for vector store size

3. **Advanced features**:
   - Real-time indexing progress with WebSockets
   - Batch processing for multiple PDFs
   - URL crawler with depth limits
   - Automatic content refresh schedules

---

## 📞 Support

For issues or questions:
1. Check `EDGE_CASES.md` for common problems
2. Verify all files were created correctly
3. Test each component independently
4. Check backend logs for error details
