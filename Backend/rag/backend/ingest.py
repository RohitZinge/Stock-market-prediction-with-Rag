"""
Document Ingestion Module
Reads PDF/TXT files and chunks them into pieces
"""

import os
from pathlib import Path
from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import CHUNK_SIZE, CHUNK_OVERLAP, DATA_FOLDER


class DocumentIngester:
    """Handles document loading and chunking"""
    
    def __init__(self):
        """Initialize the ingester with chunking strategy"""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def load_documents(self):
        """
        Load all PDF and TXT files from data folder
        Returns: List of (filename, text) tuples
        """
        documents = []
        data_path = Path(DATA_FOLDER)
        
        # Create data folder if it doesn't exist
        data_path.mkdir(exist_ok=True)
        
        # Load PDF files
        for pdf_file in data_path.glob("*.pdf"):
            print(f"📄 Loading PDF: {pdf_file.name}")
            text = self._load_pdf(pdf_file)
            documents.append((pdf_file.name, text))
        
        # Load TXT files
        for txt_file in data_path.glob("*.txt"):
            print(f"📄 Loading TXT: {txt_file.name}")
            with open(txt_file, 'r', encoding='utf-8') as f:
                text = f.read()
            documents.append((txt_file.name, text))
        
        if not documents:
            print("⚠️  No documents found in ./data folder")
            print("Please add PDF or TXT files to ./data/")
        
        return documents
    
    def _load_pdf(self, pdf_path):
        """Extract text from PDF file"""
        text = ""
        try:
            reader = PdfReader(pdf_path)
            for page_num, page in enumerate(reader.pages):
                text += page.extract_text()
                text += f"\n[Page {page_num + 1}]\n"
        except Exception as e:
            print(f"❌ Error reading PDF {pdf_path}: {e}")
        
        return text
    
    def chunk_documents(self, documents):
        """
        Split documents into chunks
        Returns: List of chunks with metadata
        """
        chunks = []
        
        for filename, text in documents:
            print(f"✂️  Chunking {filename}...")
            
            # Split text into chunks
            text_chunks = self.text_splitter.split_text(text)
            
            # Create chunks with metadata
            for i, chunk in enumerate(text_chunks):
                chunks.append({
                    "content": chunk,
                    "metadata": {
                        "source": filename,
                        "chunk_id": i
                    }
                })
        
        print(f"✅ Total chunks created: {len(chunks)}")
        return chunks


def ingest_and_prepare():
    """Main function to load and chunk documents"""
    ingester = DocumentIngester()
    documents = ingester.load_documents()
    chunks = ingester.chunk_documents(documents)
    return chunks


if __name__ == "__main__":
    # Test the ingestion
    chunks = ingest_and_prepare()
    if chunks:
        print(f"\n📊 Sample chunk:\n{chunks[0]['content'][:200]}...")
