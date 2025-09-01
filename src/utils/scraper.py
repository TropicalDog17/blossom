"""Web scraping utilities."""
import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, Optional
import json
import re
from urllib.parse import urlparse
import io
# [MVP DEMO 2024-06-09 16:07 UTC] Add PDF extraction
try:
    from pdfminer.high_level import extract_text as pdf_extract_text
    from pdfminer.pdfparser import PDFSyntaxError
    from pdfminer.pdfdocument import PDFTextExtractionNotAllowed
    from pdfminer.pdfpage import PDFPage
    from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
    from pdfminer.converter import TextConverter
    from pdfminer.layout import LAParams
    import PyPDF2
except ImportError:
    pdf_extract_text = None
    PDFSyntaxError = None
    PDFTextExtractionNotAllowed = None
    PyPDF2 = None

try:
    import docx
except ImportError:
    docx = None

def extract_docx_content(file_bytes: bytes) -> str:
    if docx is None:
        print("python-docx is not installed. Cannot extract DOCX content.")
        return ''
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        return '\n'.join([para.text for para in doc.paragraphs])
    except Exception as e:
        print(f"Error extracting DOCX: {str(e)}")
        return ''

def extract_txt_content(file_bytes: bytes) -> str:
    try:
        return file_bytes.decode('utf-8', errors='replace')
    except Exception as e:
        print(f"Error extracting TXT: {str(e)}")
        return ''

def scrape_url(url: str) -> Optional[Dict[str, Any]]:
    """Scrape content from a URL.
    
    Args:
        url: URL to scrape
        
    Returns:
        Dictionary containing scraped content and metadata
    """
    try:
        # Set up headers to mimic a browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
            'Referer': 'https://www.google.com/'
        }
        
        # Parse domain
        domain = urlparse(url).netloc
        
        # Handle different URL patterns
        if "medium.com" in domain:
            url = url.replace("medium.com", "medium.com/api/articles")
        elif "substack.com" in domain:
            url = url.replace("substack.com", "substack.com/api/v1/posts")
        elif "mirror.xyz" in domain:
            url = url.replace("mirror.xyz", "mirror.xyz/api/posts")
        elif "coingecko.com" in domain:
            headers['Cookie'] = 'cf_clearance=1; _gcl_au=1.1.1234567890.1234567890'
        elif "gate.io" in domain:
            headers['Cookie'] = '_ga=GA1.1.1234567890.1234567890; _gid=GA1.1.1234567890.1234567890'
            
        # Make request with timeout and retries
        session = requests.Session()
        retries = requests.adapters.Retry(total=3, backoff_factor=0.5)
        session.mount('http://', requests.adapters.HTTPAdapter(max_retries=retries))
        session.mount('https://', requests.adapters.HTTPAdapter(max_retries=retries))
        
        response = session.get(url, headers=headers, timeout=10, allow_redirects=True)
        response.raise_for_status()
        
        # Handle different content types
        content_type = response.headers.get('content-type', '').lower()
        if 'application/json' in content_type:
            data = response.json()
            content = data.get('content', '') or data.get('body', '') or data.get('text', '')
            metadata = {
                'title': data.get('title', ''),
                'description': data.get('description', '') or data.get('subtitle', ''),
                'keywords': data.get('tags', [])
            }
        else:
            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove unwanted elements
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe', 'noscript']):
                element.decompose()
                
            # Try to find main content
            main_content = None
            for selector in [
                'article', 'main', '.content', '.post-content', '.article-content',
                '#content', '#main-content', '[role="main"]', '.entry-content',
                '.post', '.article', '.blog-post', '.markdown-body'
            ]:
                main_content = soup.select_one(selector)
                if main_content:
                    break
                    
            # Extract content
            if main_content:
                content = main_content.get_text()
            else:
                # Try to find content by looking for the largest text block
                text_blocks = []
                for tag in soup.find_all(['p', 'div', 'section']):
                    text = tag.get_text().strip()
                    if len(text) > 100:  # Only consider blocks with substantial text
                        text_blocks.append(text)
                
                if text_blocks:
                    # Use the largest text block
                    content = max(text_blocks, key=len)
                else:
                    content = soup.get_text()
                
            # Clean content
            content = ' '.join(line.strip() for line in content.splitlines() if line.strip())
            content = ' '.join(content.split())  # Normalize whitespace
            content = re.sub(r'\s+', ' ', content)  # Remove multiple spaces
            
            # Extract metadata
            metadata = {
                'title': '',
                'description': '',
                'keywords': ''
            }
            
            # Try different meta tag patterns
            meta_tags = {
                'title': [
                    {'name': 'title'},
                    {'property': 'og:title'},
                    {'name': 'twitter:title'}
                ],
                'description': [
                    {'name': 'description'},
                    {'property': 'og:description'},
                    {'name': 'twitter:description'}
                ],
                'keywords': [
                    {'name': 'keywords'},
                    {'property': 'article:tag'},
                    {'name': 'news_keywords'}
                ]
            }
            
            # Try to get title from different sources
            if soup.title:
                metadata['title'] = soup.title.string
            
            for field, patterns in meta_tags.items():
                if not metadata[field]:  # Only look for alternatives if not found yet
                    for pattern in patterns:
                        meta = soup.find('meta', pattern)
                        if meta and meta.get('content'):
                            metadata[field] = meta['content']
                            break
                            
            # Try to extract title from h1 if still not found
            if not metadata['title'] and soup.h1:
                metadata['title'] = soup.h1.get_text().strip()
        
        # Ensure content is not too long
        max_length = 10000  # Adjust as needed
        if len(content) > max_length:
            content = content[:max_length] + "..."
            
        # Clean metadata
        for key in metadata:
            if isinstance(metadata[key], str):
                metadata[key] = metadata[key].strip()
            
        # PDF extraction (update return for warnings)
        if url.lower().endswith('.pdf') or 'application/pdf' in content_type:
            if pdf_extract_text is None or PyPDF2 is None:
                warning = "pdfminer.six and/or PyPDF2 is not installed. Cannot extract PDF content."
                print(warning)
                return {'content': '', 'metadata': {'warning': warning}}
            try:
                pdf_bytes = response.content
                try:
                    text = pdf_extract_text(io.BytesIO(pdf_bytes))
                except (PDFSyntaxError, PDFTextExtractionNotAllowed) as e:
                    warning = f"PDF extraction error: {str(e)}"
                    print(warning)
                    text = ''
                metadata = {'title': '', 'description': '', 'keywords': '', 'author': ''}
                try:
                    reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
                    doc_info = reader.metadata
                    if doc_info:
                        metadata['title'] = doc_info.title or ''
                        metadata['author'] = doc_info.author or ''
                        metadata['description'] = doc_info.subject or ''
                        metadata['keywords'] = doc_info.keywords or ''
                except Exception as e:
                    warning = f"Warning: Could not extract PDF metadata: {str(e)}"
                    print(warning)
                    metadata['warning'] = warning
                content = text.strip() if text else ''
                if not content:
                    warning = f"Warning: No text extracted from PDF at {url}"
                    print(warning)
                    metadata['warning'] = warning
                return {'content': content, 'metadata': metadata}
            except Exception as e:
                warning = f"Error extracting PDF from {url}: {str(e)}"
                print(warning)
                return {'content': '', 'metadata': {'warning': warning}}
        # DOCX extraction (update return for warnings)
        if url.lower().endswith('.docx') or 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' in content_type:
            if docx is None:
                warning = "python-docx is not installed. Cannot extract DOCX content."
                print(warning)
                return {'content': '', 'metadata': {'warning': warning}}
            content = extract_docx_content(response.content)
            metadata = {'title': '', 'description': '', 'keywords': '', 'author': ''}
            if not content:
                warning = f"Warning: No text extracted from DOCX at {url}"
                print(warning)
                metadata['warning'] = warning
            return {'content': content, 'metadata': metadata}
        # TXT extraction (update return for warnings)
        if url.lower().endswith('.txt') or 'text/plain' in content_type:
            content = extract_txt_content(response.content)
            metadata = {'title': '', 'description': '', 'keywords': '', 'author': ''}
            if not content:
                warning = f"Warning: No text extracted from TXT at {url}"
                print(warning)
                metadata['warning'] = warning
            return {'content': content, 'metadata': metadata}

        return {
            'content': content,
            'metadata': metadata
        }
        
    except Exception as e:
        print(f"Error scraping {url}: {str(e)}")
        return None