"""
New API endpoints for PDF upload and Web URL ingestion
Add these routes to your FastAPI app.py
"""

from fastapi import UploadFile, File, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List
import uuid
import traceback
from rag_pipeline import get_rag_pipeline
from pdf_ingester import chunk_pdf_bytes
from web_ingester import chunk_web_url


class URLIngestionRequest(BaseModel):
    """Request model for URL ingestion"""
    url: str
    
    class Config:
        json_schema_extra = {
            "example": {"url": "https://www.investopedia.com/terms"}
        }


class IngestionResponse(BaseModel):
    """Response for ingestion operations"""
    status: str
    chunks_added: int
    source_type: str
    upload_id: str
    details: str


async def ingest_pdf(file: UploadFile = File(...)) -> IngestionResponse:
    """
    POST /ingest/pdf
    Upload a PDF file to the knowledge base
    
    Returns: Number of chunks added to vector store
    """
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            print(f"❌ Invalid file type: {file.filename}")
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Read file
        contents = await file.read()
        if not contents:
            print(f"❌ Empty file uploaded: {file.filename}")
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        # Generate upload ID for tracking
        upload_id = str(uuid.uuid4())[:8]
        
        # Chunk the PDF
        print(f"📎 Processing PDF: {file.filename} (Upload ID: {upload_id})")
        chunks = chunk_pdf_bytes(contents, file.filename, upload_id)
        print(f"📎 Created {len(chunks)} chunks from PDF")
        
        # Add to vector store
        print(f"📎 Getting RAG pipeline...")
        pipeline = get_rag_pipeline()
        print(f"📎 Adding documents to vector store...")
        num_added = pipeline.add_documents(chunks)
        
        print(f"✅ Successfully added {num_added} chunks from {file.filename}")
        return IngestionResponse(
            status="success",
            chunks_added=num_added,
            source_type="pdf",
            upload_id=upload_id,
            details=f"Added {file.filename} ({num_added} chunks)"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"PDF ingestion error: {str(e)}\n{traceback.format_exc()}"
        print(f"❌ Error: {error_msg}")
        raise HTTPException(status_code=500, detail=f"PDF ingestion failed: {str(e)}")


async def ingest_url(request: URLIngestionRequest) -> IngestionResponse:
    """
    POST /ingest/url
    Ingest content from a URL
    
    Returns: Number of chunks added to vector store
    """
    try:
        url = request.url.strip()
        if not url:
            raise HTTPException(status_code=400, detail="URL cannot be empty")
        
        # Generate upload ID for tracking
        upload_id = str(uuid.uuid4())[:8]
        
        # Chunk the web content
        print(f"🌐 Processing URL: {url}")
        chunks = chunk_web_url(url, upload_id)
        
        # Add to vector store
        pipeline = get_rag_pipeline()
        num_added = pipeline.add_documents(chunks)
        
        return IngestionResponse(
            status="success",
            chunks_added=num_added,
            source_type="web",
            upload_id=upload_id,
            details=f"Added {url} ({num_added} chunks)"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"URL ingestion error: {str(e)}\n{traceback.format_exc()}"
        print(f"Error: {error_msg}")
        raise HTTPException(status_code=500, detail=f"URL ingestion failed: {str(e)}")


# ============================================================================
# ADD THESE ROUTES TO YOUR app.py:
# ============================================================================
"""
from fastapi import File, UploadFile
from ingestion_api import ingest_pdf, ingest_url, URLIngestionRequest, IngestionResponse

# Add these two routes to your FastAPI app:

@app.post("/ingest/pdf", response_model=IngestionResponse, tags=["Ingestion"])
async def upload_pdf(file: UploadFile = File(...)):
    \"\"\"Upload a PDF file to the knowledge base\"\"\"
    return await ingest_pdf(file)


@app.post("/ingest/url", response_model=IngestionResponse, tags=["Ingestion"])
async def upload_url(request: URLIngestionRequest):
    \"\"\"Ingest content from a URL\"\"\"
    return await ingest_url(request)

"""
