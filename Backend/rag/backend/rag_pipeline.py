"""
RAG Pipeline Module
Core RAG logic: embedding → retrieval → prompt augmentation → LLM response
"""

import os
from typing import Any, Dict, List, Tuple

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_classic.chains.retrieval import create_retrieval_chain

from ingest import ingest_and_prepare
from config import (
    EMBEDDING_MODEL,
    VECTOR_STORE_PATH,
    TOP_K_RETRIEVAL,
    SYSTEM_PROMPT,
    GOOGLE_API_KEY,
    LLM_MODEL,
    LLM_TEMPERATURE,
)


class RAGPipeline:
    def __init__(self):
        self.embeddings = None
        self.vector_store = None
        self.llm = None
        self.chain = None
        self.retriever = None  # Will be set in setup_chain()

    def setup_embeddings(self):
        print("🔧 Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        print("✅ Embeddings loaded")

    def setup_vector_store(self, rebuild: bool = False):
        print("🔧 Setting up vector store...")

        if os.path.exists(VECTOR_STORE_PATH) and not rebuild:
            print("📂 Loading existing vector store...")
            self.vector_store = FAISS.load_local(
                VECTOR_STORE_PATH,
                self.embeddings,
                allow_dangerous_deserialization=True,
            )
            print("✅ Vector store loaded")
            return

        print("📄 Ingesting documents...")
        chunks = ingest_and_prepare()
        if not chunks:
            raise RuntimeError("❌ No documents found in backend/data (add .txt/.pdf).")

        texts = [c["content"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]

        print("🔄 Creating embeddings and vector store...")
        self.vector_store = FAISS.from_texts(
            texts=texts,
            embedding=self.embeddings,
            metadatas=metadatas,
        )

        os.makedirs(VECTOR_STORE_PATH, exist_ok=True)
        self.vector_store.save_local(VECTOR_STORE_PATH)
        print(f"✅ Vector store created and saved to {VECTOR_STORE_PATH}")

    def setup_llm(self):
        print("🔧 Loading Google Gemini LLM...")
        if not GOOGLE_API_KEY or "paste" in GOOGLE_API_KEY.lower():
            raise RuntimeError("❌ GOOGLE_API_KEY not set in config.py")

        os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

        try:
            self.llm = ChatGoogleGenerativeAI(
                model=LLM_MODEL,
                temperature=LLM_TEMPERATURE,
                google_api_key=GOOGLE_API_KEY,
            )
            print("✅ Google Gemini LLM loaded")

            if self.llm is None:
                raise RuntimeError(f"❌ Failed to initialize LLM with model '{LLM_MODEL}'.")

        except Exception as e:
            print(f"❌ Failed to initialize LLM with model '{LLM_MODEL}': {e}")
            raise RuntimeError(
                "LLM initialization failed. The configured model may not be available for your API/version. "
                "Open the `config.py` file and set `LLM_MODEL` to a supported model for your account/API. "
                "You can call ListModels on your Google GenAI account to see available models."
            ) from e

        

    def setup_chain(self):
        print("🔧 Setting up Retrieval chain...")

        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": TOP_K_RETRIEVAL})
        retriever = self.retriever

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "Answer using ONLY the context.\n\nContext:\n{context}\n\nQuestion:\n{input}\n\nAnswer:",
                ),
            ]
        )

        combine_chain = create_stuff_documents_chain(self.llm, prompt)
        self.chain = create_retrieval_chain(retriever, combine_chain)

        print("✅ Retrieval chain ready")

    def initialize(self, rebuild_vector_store: bool = False):
        print("\n🚀 Initializing RAG Pipeline...\n")
        self.setup_embeddings()
        self.setup_vector_store(rebuild=rebuild_vector_store)
        self.setup_llm()
        self.setup_chain()
        print("\n✅ RAG Pipeline initialized successfully!\n")

    def query(self, question: str) -> Tuple[str, List[Dict[str, Any]]]:
        if not self.chain:
            raise RuntimeError("RAG pipeline not initialized")

        result = self.chain.invoke({"input": question})

        answer = result.get("answer", "")
        docs = result.get("context", [])

        sources: List[Dict[str, Any]] = []
        for d in docs:
            source_info = {
                "source": d.metadata.get("source", "Unknown"),
                "chunk_id": d.metadata.get("chunk_id", -1),
            }
            
            # Enrich citations based on source type
            if d.metadata.get("source") == "pdf":
                source_info["filename"] = d.metadata.get("filename", "Unknown")
                source_info["page_num"] = d.metadata.get("page_num", 1)
                source_info["upload_id"] = d.metadata.get("upload_id")
            
            elif d.metadata.get("source") == "web":
                source_info["url"] = d.metadata.get("url", "Unknown")
                source_info["crawl_timestamp"] = d.metadata.get("crawl_timestamp")
            
            sources.append(source_info)

        return answer, sources

    def add_documents(self, chunks: List[Dict[str, Any]]) -> int:
        """
        Dynamically add chunks to vector store (for PDFs, web content, etc.)
        
        Args:
            chunks: List of dicts with 'content' and 'metadata' keys
            
        Returns:
            Number of chunks added
        """
        if not self.vector_store:
            raise RuntimeError("Vector store not initialized")
        
        from langchain_core.documents import Document
        
        # Convert to LangChain Document format
        documents = [
            Document(page_content=chunk["content"], metadata=chunk["metadata"])
            for chunk in chunks
        ]
        
        # Add to FAISS vector store
        try:
            self.vector_store.add_documents(documents)
            # Persist the updated vector store
            self.vector_store.save_local(VECTOR_STORE_PATH)
            print(f"✅ Added {len(documents)} documents to vector store")
            return len(documents)
        except Exception as e:
            print(f"❌ Error adding documents: {e}")
            raise RuntimeError(f"Failed to add documents to vector store: {str(e)}")


rag_pipeline = None


def get_rag_pipeline():
    global rag_pipeline
    if rag_pipeline is None:
        rag_pipeline = RAGPipeline()
        rag_pipeline.initialize(rebuild_vector_store=False)
    return rag_pipeline
