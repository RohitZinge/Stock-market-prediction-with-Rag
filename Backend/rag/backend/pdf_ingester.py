"""
PDF Ingestion Module
Extracts text from uploaded PDFs and chunks them
"""

import os
from io import BytesIO
from typing import List, Dict, Any, Tuple
from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import CHUNK_SIZE, CHUNK_OVERLAP
import traceback


class PDFIngester:
    """Handles PDF file ingestion and chunking"""
    
    def __init__(self):
        """Initialize with same chunking strategy as main pipeline"""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def extract_text_from_bytes(self, pdf_bytes: bytes, filename: str) -> Tuple[str, Dict[str, int]]:
        """
        Extract text and page info from PDF bytes
        
        Args:
            pdf_bytes: PDF file content as bytes
            filename: Original filename for metadata
            
        Returns:
            (extracted_text, page_info_dict)
        """
        text = ""
        page_info = {}
        
        try:
            pdf_file = BytesIO(pdf_bytes)
            reader = PdfReader(pdf_file)
            num_pages = len(reader.pages)
            page_info["total_pages"] = num_pages
            
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                text += page_text
                text += f"\n[Page {page_num + 1}]\n"
            
            if not text.strip():
                raise ValueError(f"No extractable text found in {filename}")
                
            print(f"Extracted {num_pages} pages from {filename}")
            
        except Exception as e:
            error_msg = f"Error extracting PDF {filename}: {e}\n{traceback.format_exc()}"
            print(error_msg)
            raise RuntimeError(f"PDF extraction failed for {filename}: {str(e)}")
        
        return text, page_info
    
    def chunk_pdf(
        self, 
        pdf_bytes: bytes, 
        filename: str, 
        upload_id: str,
        source_type: str = "pdf"
    ) -> List[Dict[str, Any]]:
        """
        Extract, chunk, and prepare PDF for vector store
        
        Args:
            pdf_bytes: PDF content as bytes
            filename: Original filename
            upload_id: Unique session/upload identifier
            source_type: Source type (default: "pdf")
            
        Returns:
            List of chunks with metadata
        """
        # Extract text
        text, page_info = self.extract_text_from_bytes(pdf_bytes, filename)
        
        # Split into chunks
        text_chunks = self.text_splitter.split_text(text)
        
        # Create chunks with rich metadata
        chunks = []
        for chunk_id, chunk_text in enumerate(text_chunks):
            # Try to infer page number from chunk text
            page_num = self._infer_page_number(chunk_text)
            
            chunks.append({
                "content": chunk_text,
                "metadata": {
                    "source": source_type,
                    "filename": filename,
                    "upload_id": upload_id,
                    "chunk_id": chunk_id,
                    "page_num": page_num if page_num else 1,
                    "total_pages": page_info.get("total_pages", 0)
                }
            })
        
        print(f"✂️  Created {len(chunks)} chunks from {filename}")
        return chunks
    
    def _infer_page_number(self, chunk_text: str) -> int:
        """Try to extract page number from chunk text"""
        import re
        match = re.search(r'\[Page (\d+)\]', chunk_text)
        return int(match.group(1)) if match else 1


def chunk_pdf_bytes(
    pdf_bytes: bytes, 
    filename: str, 
    upload_id: str
) -> List[Dict[str, Any]]:
    """
    Convenience function to quickly chunk a PDF file from bytes
    
    Usage:
        chunks = chunk_pdf_bytes(pdf_bytes, "myfile.pdf", session_id)
        vector_store.add_documents(chunks)
    """
    ingester = PDFIngester()
    return ingester.chunk_pdf(pdf_bytes, filename, upload_id)
