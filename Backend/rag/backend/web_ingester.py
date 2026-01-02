"""
Web Content Ingestion Module
Scrapes and cleans web content, extracts text, chunks it
"""

from typing import List, Dict, Any
from datetime import datetime
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import CHUNK_SIZE, CHUNK_OVERLAP
import requests
from html.parser import HTMLParser
import re


class HTMLStripper(HTMLParser):
    """HTML parser that extracts only text content"""
    
    def __init__(self):
        super().__init__()
        self.reset()
        self.strict = False
        self.convert_charrefs = True
        self.text = []
        self.skip_content = False
        # Tags to skip entirely
        self.skip_tags = {
            'script', 'style', 'meta', 'noscript', 'nav', 'footer',
            'head', 'link', 'form', 'button', 'iframe'
        }
    
    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.skip_tags:
            self.skip_content = True
    
    def handle_endtag(self, tag):
        if tag.lower() in self.skip_tags:
            self.skip_content = False
        elif tag in ['p', 'div', 'br', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            self.text.append('\n')
    
    def handle_data(self, d):
        if not self.skip_content:
            self.text.append(d)
    
    def get_text(self):
        return ''.join(self.text)


class WebIngester:
    """Handles web content ingestion and chunking"""
    
    def __init__(self):
        """Initialize with same chunking strategy as main pipeline"""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""]
        )
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_and_clean_html(self, url: str, timeout: int = 10) -> str:
        """
        Fetch webpage and extract clean text content
        
        Args:
            url: URL to fetch
            timeout: Request timeout in seconds
            
        Returns:
            Cleaned text content
            
        Raises:
            RuntimeError: If fetch fails or content is invalid
        """
        try:
            # Validate URL
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            print(f"🌐 Fetching: {url}")
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            
            # Extract text from HTML
            stripper = HTMLStripper()
            stripper.feed(response.text)
            text = stripper.get_text()
            
            # Clean up text
            text = self._clean_text(text)
            
            if not text.strip():
                raise ValueError("No readable content extracted from webpage")
            
            print(f"✅ Extracted {len(text)} characters from {url}")
            return text
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to fetch {url}: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"Error processing {url}: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove common boilerplate patterns
        text = re.sub(r'(?:Cookie|Privacy|Terms).*?(?=\n|$)', '', text, flags=re.IGNORECASE)
        # Restore paragraph breaks
        text = re.sub(r'(?<=[.!?])\s+(?=[A-Z])', '\n', text)
        return text.strip()
    
    def chunk_web_content(
        self,
        url: str,
        upload_id: str,
        timeout: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Fetch, clean, chunk and prepare web content for vector store
        
        Args:
            url: URL to scrape
            upload_id: Unique session/ingestion identifier
            timeout: Request timeout
            
        Returns:
            List of chunks with metadata
        """
        # Fetch and clean
        text = self.fetch_and_clean_html(url, timeout)
        
        # Split into chunks
        text_chunks = self.text_splitter.split_text(text)
        
        # Create chunks with rich metadata
        chunks = []
        crawl_timestamp = datetime.utcnow().isoformat()
        
        for chunk_id, chunk_text in enumerate(text_chunks):
            chunks.append({
                "content": chunk_text,
                "metadata": {
                    "source": "web",
                    "url": url,
                    "upload_id": upload_id,
                    "chunk_id": chunk_id,
                    "crawl_timestamp": crawl_timestamp
                }
            })
        
        print(f"✂️  Created {len(chunks)} chunks from {url}")
        return chunks


def chunk_web_url(
    url: str,
    upload_id: str
) -> List[Dict[str, Any]]:
    """
    Convenience function to quickly chunk a webpage
    
    Usage:
        chunks = chunk_web_url("https://example.com", session_id)
        vector_store.add_documents(chunks)
    """
    ingester = WebIngester()
    return ingester.chunk_web_content(url, upload_id)
