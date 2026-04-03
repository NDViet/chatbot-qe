"""
Document processing utilities for parsing and chunking documents.
"""

import re
import logging
from typing import List, Dict, Any
from pathlib import Path

from langchain.text_splitter import RecursiveCharacterTextSplitter
import markdown
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Process documents: parse, chunk, extract metadata."""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def parse_document(self, content: str, file_ext: str) -> str:
        """
        Parse document based on file type.
        
        Args:
            content: Raw document content
            file_ext: File extension (.md, .rst, .html, etc.)
        
        Returns:
            Parsed text content
        """
        if file_ext in ['.md', '.markdown']:
            return self.parse_markdown(content)
        elif file_ext in ['.rst']:
            return self.parse_rst(content)
        elif file_ext in ['.html', '.htm']:
            return self.parse_html(content)
        elif file_ext in ['.txt']:
            return content
        elif file_ext in ['.pdf']:
            # PDF parsing requires pypdf or similar
            logger.warning(f"PDF parsing not yet implemented for {file_ext}")
            return content
        else:
            # Default: treat as plain text
            return content
    
    def parse_markdown(self, content: str) -> str:
        """Parse Markdown to plain text."""
        try:
            # Convert markdown to HTML
            html = markdown.markdown(content, extensions=['extra', 'codehilite'])
            
            # Extract text from HTML
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove code blocks (we'll keep them as-is)
            # Get text while preserving some structure
            text = soup.get_text(separator='\n', strip=True)
            
            return text
        except Exception as e:
            logger.error(f"Failed to parse markdown: {e}")
            # Fallback: return raw content
            return content
    
    def parse_rst(self, content: str) -> str:
        """Parse reStructuredText to plain text."""
        try:
            # Basic RST parsing - remove directives and roles
            # This is a simple implementation; consider using docutils for full parsing
            
            # Remove directives (.. directive::)
            content = re.sub(r'\.\.\s+\w+::[^\n]*\n(?:\s+[^\n]+\n)*', '', content)
            
            # Remove roles (:role:`text`)
            content = re.sub(r':\w+:`([^`]+)`', r'\1', content)
            
            # Remove inline markup
            content = re.sub(r'\*\*([^\*]+)\*\*', r'\1', content)  # Bold
            content = re.sub(r'\*([^\*]+)\*', r'\1', content)  # Italic
            content = re.sub(r'``([^`]+)``', r'\1', content)  # Code
            
            return content
        except Exception as e:
            logger.error(f"Failed to parse RST: {e}")
            return content
    
    def parse_html(self, content: str) -> str:
        """Parse HTML to plain text."""
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(['script', 'style']):
                script.decompose()
            
            # Get text
            text = soup.get_text(separator='\n', strip=True)
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            text = '\n'.join(line for line in lines if line)
            
            return text
        except Exception as e:
            logger.error(f"Failed to parse HTML: {e}")
            return content
    
    def chunk_document(self, content: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Chunk document into smaller pieces with metadata.
        
        Args:
            content: Document content
            metadata: Document metadata
        
        Returns:
            List of chunks with metadata
        """
        try:
            # Split text into chunks
            chunks = self.text_splitter.split_text(content)
            
            # Create chunk objects with metadata
            chunk_objects = []
            for i, chunk in enumerate(chunks):
                chunk_objects.append({
                    'content': chunk,
                    'metadata': {
                        'chunk_index': i,
                        'chunk_count': len(chunks),
                        'chunk_size': len(chunk),
                        'start_char': sum(len(c) for c in chunks[:i]),
                        'end_char': sum(len(c) for c in chunks[:i+1])
                    }
                })
            
            return chunk_objects
            
        except Exception as e:
            logger.error(f"Failed to chunk document: {e}")
            # Fallback: return entire content as single chunk
            return [{
                'content': content,
                'metadata': {
                    'chunk_index': 0,
                    'chunk_count': 1,
                    'chunk_size': len(content)
                }
            }]
    
    def extract_title(self, content: str, file_path: str) -> str:
        """
        Extract title from content or filename.
        
        Args:
            content: Document content
            file_path: File path
        
        Returns:
            Document title
        """
        # Try to extract from first heading
        lines = content.split('\n')
        for line in lines[:10]:  # Check first 10 lines
            line = line.strip()
            
            # Markdown heading
            if line.startswith('#'):
                title = line.lstrip('#').strip()
                if title:
                    return title
            
            # RST heading (underlined)
            if len(line) > 0 and len(lines) > lines.index(line) + 1:
                next_line = lines[lines.index(line) + 1].strip()
                if next_line and all(c in '=-~^"' for c in next_line):
                    return line
        
        # Fallback to filename
        filename = Path(file_path).stem
        # Convert snake_case and kebab-case to Title Case
        title = filename.replace('_', ' ').replace('-', ' ').title()
        return title
    
    def infer_category(self, file_path: str) -> str:
        """
        Infer document category from file path.
        
        Args:
            file_path: Relative file path
        
        Returns:
            Category string
        """
        path_lower = file_path.lower()
        
        # Check path components
        if any(keyword in path_lower for keyword in ['test', 'testing', 'automation', 'selenium', 'katalon']):
            return 'test_automation'
        elif any(keyword in path_lower for keyword in ['api', 'rest', 'graphql', 'endpoint']):
            return 'api_testing'
        elif any(keyword in path_lower for keyword in ['best-practice', 'guide', 'guideline', 'standard']):
            return 'best_practices'
        elif any(keyword in path_lower for keyword in ['troubleshoot', 'debug', 'error', 'issue']):
            return 'troubleshooting'
        elif any(keyword in path_lower for keyword in ['tutorial', 'getting-started', 'quickstart', 'intro']):
            return 'tutorial'
        elif any(keyword in path_lower for keyword in ['reference', 'api-doc', 'specification']):
            return 'reference'
        elif any(keyword in path_lower for keyword in ['example', 'sample', 'demo']):
            return 'examples'
        else:
            return 'general'
    
    def extract_code_blocks(self, content: str) -> List[Dict[str, str]]:
        """
        Extract code blocks from markdown content.
        
        Args:
            content: Document content
        
        Returns:
            List of code blocks with language and content
        """
        code_blocks = []
        
        # Match fenced code blocks
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.finditer(pattern, content, re.DOTALL)
        
        for match in matches:
            language = match.group(1) or 'text'
            code = match.group(2).strip()
            code_blocks.append({
                'language': language,
                'code': code
            })
        
        return code_blocks
    
    def clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw text
        
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        # Normalize unicode characters
        text = text.encode('utf-8', 'ignore').decode('utf-8')
        
        return text
