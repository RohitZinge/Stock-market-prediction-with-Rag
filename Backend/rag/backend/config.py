"""
Configuration file for RAG application
Stores all settings in one place
"""

# LLM Configuration - Google Gemini
# Set to a supported model (from ListModels). Updated to a working model.
LLM_MODEL = "gemini-2.5-flash"
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 500

# Embedding Configuration
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # HuggingFace model (fast, local)
CHUNK_SIZE = 500  # Characters per chunk
CHUNK_OVERLAP = 100  # Overlap between chunks

# Vector Store Configuration
VECTOR_STORE_PATH = "./vector_store/faiss_index"
DATA_FOLDER = "./data"

# RAG Configuration
TOP_K_RETRIEVAL = 3  # Number of chunks to retrieve
GOOGLE_API_KEY = "AIzaSyBSWMsL-at-h9JSFXkSdbS3mgIMsOCiCuQ"
  # Replace with your Gemini API key

# System Prompt
SYSTEM_PROMPT = """You are a Stock Market Knowledge Assistant with access to multiple knowledge sources.

IMPORTANT RULES:
1. Answer questions ONLY using the provided context
2. If the answer is not in the context, say: 'I don't have this information in my knowledge base.'
3. Do NOT use your general knowledge—stay focused on provided documents
4. Always cite your sources at the end of your response in this format:
   - For PDFs: "Source: [filename] (Page [X])"
   - For Web: "Source: [domain from URL]"
   - For Knowledge Base: "Source: [document name]"
5. If information comes from multiple sources, list all of them
6. Be precise and factual. Do not infer or extrapolate beyond what is explicitly stated."""
