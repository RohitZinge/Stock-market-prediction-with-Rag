"""
FastAPI Backend Server
Exposes RAG pipeline as REST API
"""

from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag_pipeline import get_rag_pipeline
from ingestion_api import ingest_pdf, ingest_url, URLIngestionRequest, IngestionResponse
import json


# Initialize FastAPI
app = FastAPI(
    title="Stock Market RAG API",
    description="RAG-based Stock Market Knowledge Assistant",
    version="1.0.0"
)

# Force RAG pipeline initialization at startup
import traceback
from rag_pipeline import get_rag_pipeline
try:
    print("\n🚦 Initializing RAG pipeline at startup...")
    get_rag_pipeline()
    print("✅ RAG pipeline initialized at startup.")
except Exception as e:
    print(f"❌ Failed to initialize RAG pipeline at startup: {e}")
    traceback.print_exc()

# Add CORS middleware (allow React frontend to communicate)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (for localhost testing)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class QueryRequest(BaseModel):
    """Request model for queries"""
    question: str
    
    class Config:
        json_schema_extra = {
            "example": {"question": "What is a stock split?"}
        }


class QueryResponse(BaseModel):
    """Response model for queries"""
    answer: str
    sources: list
    status: str


# Routes
@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint"""
    return {
        "message": "Stock Market RAG API is running",
        "docs": "/docs",
        "status": "✅ Ready"
    }


@app.post("/query", response_model=QueryResponse, tags=["RAG"])
async def query_rag(request: QueryRequest):
    """
    Main query endpoint
    Takes user question, returns answer from knowledge base
    """
    try:
        # Validate input
        if not request.question or len(request.question.strip()) == 0:
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Get RAG pipeline
        pipeline = get_rag_pipeline()
        
        # Query the pipeline
        answer, sources = pipeline.query(request.question)
        
        return QueryResponse(
            answer=answer,
            sources=sources,
            status="success"
        )
    
    except Exception as e:
        print(f"❌ Error in /query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rebuild", tags=["Admin"])
async def rebuild_vector_store():
    """
    Rebuild vector store from scratch
    Use this after adding new documents
    """
    try:
        # Get new pipeline with rebuild
        from rag_pipeline import RAGPipeline
        pipeline = RAGPipeline()
        pipeline.initialize(rebuild_vector_store=True)
        
        return {
            "status": "success",
            "message": "Vector store rebuilt successfully"
        }
    
    except Exception as e:
        print(f"❌ Error in /rebuild: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check"""
    try:
        pipeline = get_rag_pipeline()
        return {
            "status": "healthy",
            "rag_pipeline": "initialized",
            "api": "running"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


# ============================================================================
# INGESTION ENDPOINTS (NEW)
# ============================================================================

@app.post("/ingest/pdf", response_model=IngestionResponse, tags=["Ingestion"])
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF file to the knowledge base"""
    return await ingest_pdf(file)


@app.post("/ingest/url", response_model=IngestionResponse, tags=["Ingestion"])
async def upload_url(request: URLIngestionRequest):
    """Ingest content from a URL"""
    return await ingest_url(request)


# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8100,
        reload=True
    )
