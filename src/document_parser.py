#!/usr/bin/env python3
"""
Document Parser - Extract text from DOC, DOCX, PDF, TXT files
"""

import os
import re
from typing import Optional, Tuple


def extract_text_from_file(file_path: str) -> Tuple[str, str]:
    """
    Extract text content from various file formats

    Returns:
        Tuple of (extracted_text, file_type)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.txt':
        return extract_from_txt(file_path), 'txt'
    elif ext == '.docx':
        return extract_from_docx(file_path), 'docx'
    elif ext == '.doc':
        return extract_from_doc(file_path), 'doc'
    elif ext == '.pdf':
        return extract_from_pdf(file_path), 'pdf'
    elif ext == '.md':
        return extract_from_txt(file_path), 'markdown'
    elif ext == '.json':
        return extract_from_json(file_path), 'json'
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def extract_from_txt(file_path: str) -> str:
    """Extract text from TXT file"""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()


def extract_from_json(file_path: str) -> str:
    """Extract text from JSON file"""
    import json
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, list):
        # Multiple tickets
        texts = []
        for item in data:
            if isinstance(item, dict):
                title = item.get('title', item.get('summary', ''))
                desc = item.get('description', item.get('body', ''))
                texts.append(f"{title}\n\n{desc}")
        return "\n\n---\n\n".join(texts)
    elif isinstance(data, dict):
        title = data.get('title', data.get('summary', ''))
        desc = data.get('description', data.get('body', ''))
        return f"{title}\n\n{desc}"
    else:
        return str(data)


def extract_from_docx(file_path: str) -> str:
    """
    Extract text from DOCX file
    Uses zipfile to read the XML content (no external dependencies)
    """
    import zipfile
    import xml.etree.ElementTree as ET

    text_parts = []

    try:
        with zipfile.ZipFile(file_path, 'r') as docx:
            # Read the main document content
            if 'word/document.xml' in docx.namelist():
                xml_content = docx.read('word/document.xml')
                tree = ET.fromstring(xml_content)

                # Define namespace
                ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

                # Extract text from all paragraph elements
                for paragraph in tree.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
                    para_text = []
                    for text_elem in paragraph.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'):
                        if text_elem.text:
                            para_text.append(text_elem.text)
                    if para_text:
                        text_parts.append(''.join(para_text))

        return '\n'.join(text_parts)

    except zipfile.BadZipFile:
        raise ValueError("Invalid DOCX file")
    except Exception as e:
        raise ValueError(f"Failed to parse DOCX: {str(e)}")


def extract_from_doc(file_path: str) -> str:
    """
    Extract text from DOC file (older Word format)
    This is more complex - DOC files are binary OLE format
    We'll try a simple approach first
    """
    try:
        # Try reading as binary and extracting ASCII text
        with open(file_path, 'rb') as f:
            content = f.read()

        # DOC files have text embedded, try to extract readable portions
        # This is a simplified approach - may not work for all DOC files
        text = content.decode('utf-8', errors='ignore')

        # Clean up binary artifacts
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)

        # Try to find actual content (often between specific markers)
        # This is heuristic and may not work for all files
        lines = text.split('\n')
        clean_lines = []
        for line in lines:
            line = line.strip()
            # Skip lines that are mostly non-printable or very short
            printable_ratio = sum(c.isprintable() for c in line) / max(len(line), 1)
            if len(line) > 3 and printable_ratio > 0.8:
                clean_lines.append(line)

        result = '\n'.join(clean_lines)

        if len(result) < 100:
            return "Note: Could not fully parse .DOC file. Please convert to .DOCX or .TXT format for better results.\n\n" + result

        return result

    except Exception as e:
        raise ValueError(f"Failed to parse DOC file: {str(e)}. Please convert to DOCX or TXT format.")


def extract_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF file
    Uses a simple approach without external dependencies
    """
    try:
        with open(file_path, 'rb') as f:
            content = f.read()

        # Simple PDF text extraction (works for text-based PDFs, not scanned images)
        text_parts = []

        # Find text between BT (begin text) and ET (end text) markers
        # This is a very simplified PDF parser
        content_str = content.decode('latin-1', errors='ignore')

        # Look for text objects
        pattern = r'\(([^)]+)\)'
        matches = re.findall(pattern, content_str)

        for match in matches:
            # Clean up PDF escape sequences
            cleaned = match.replace('\\n', '\n').replace('\\r', '\r')
            cleaned = re.sub(r'\\[0-9]{3}', '', cleaned)
            if len(cleaned) > 2 and cleaned.isprintable():
                text_parts.append(cleaned)

        result = ' '.join(text_parts)

        if len(result) < 100:
            return "Note: Could not fully parse PDF. The PDF might be image-based or encrypted. Please convert to TXT format for better results.\n\n" + result

        return result

    except Exception as e:
        raise ValueError(f"Failed to parse PDF: {str(e)}. Please convert to TXT format.")


def extract_title_from_text(text: str) -> Tuple[str, str]:
    """
    Try to extract a title from the beginning of the text
    Returns (title, remaining_description)
    """
    lines = text.strip().split('\n')

    if not lines:
        return "Untitled", text

    # First non-empty line is likely the title
    title = ""
    desc_start = 0

    for i, line in enumerate(lines):
        line = line.strip()
        if line:
            # Check if it looks like a JIRA ID
            jira_match = re.match(r'^([A-Z]+-\d+)', line)
            if jira_match or len(line) < 200:
                title = line
                desc_start = i + 1
                break

    if not title:
        title = "Uploaded Document"

    description = '\n'.join(lines[desc_start:]).strip()

    return title, description


def parse_uploaded_file(file_path: str) -> dict:
    """
    Parse an uploaded file and return structured data for estimation
    """
    text, file_type = extract_text_from_file(file_path)
    title, description = extract_title_from_text(text)

    return {
        'title': title,
        'description': description,
        'file_type': file_type,
        'text_length': len(text),
        'raw_text': text
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python document_parser.py <file_path>")
        sys.exit(1)

    file_path = sys.argv[1]

    try:
        result = parse_uploaded_file(file_path)
        print(f"File Type: {result['file_type']}")
        print(f"Title: {result['title']}")
        print(f"Text Length: {result['text_length']} chars")
        print(f"\nDescription Preview:\n{result['description'][:500]}...")
    except Exception as e:
        print(f"Error: {e}")

