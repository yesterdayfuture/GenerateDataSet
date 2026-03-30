import os
from pathlib import Path
from typing import Optional, List
import PyPDF2
from docx import Document

class FileContentExtractor:
    @staticmethod
    def extract_text(file_path: str, file_type: str) -> str:
        if file_type == '.txt':
            return FileContentExtractor.extract_from_txt(file_path)
        elif file_type == '.pdf':
            return FileContentExtractor.extract_from_pdf(file_path)
        elif file_type == '.docx':
            return FileContentExtractor.extract_from_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    @staticmethod
    def extract_from_txt(file_path: str) -> str:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    @staticmethod
    def extract_from_pdf(file_path: str) -> str:
        text = []
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        return "\n".join(text)

    @staticmethod
    def extract_from_docx(file_path: str) -> str:
        doc = Document(file_path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        return "\n".join(paragraphs)

    @staticmethod
    def split_into_paragraphs(text: str, chunk_size: int = 500) -> List[str]:
        paragraphs = []
        current_chunk = []
        current_length = 0

        for line in text.split('\n'):
            line = line.strip()
            if not line:
                continue

            if current_length + len(line) > chunk_size and current_chunk:
                paragraphs.append('\n'.join(current_chunk))
                current_chunk = []
                current_length = 0

            current_chunk.append(line)
            current_length += len(line)

        if current_chunk:
            paragraphs.append('\n'.join(current_chunk))

        return paragraphs

    @staticmethod
    def get_file_content(file_path: str, file_type: str, page: int = 1, page_size: int = 1000) -> dict:
        full_text = FileContentExtractor.extract_text(file_path, file_type)
        paragraphs = FileContentExtractor.split_into_paragraphs(full_text)

        total_pages = (len(paragraphs) + page_size - 1) // page_size
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        current_content = paragraphs[start_idx:end_idx]

        return {
            "content": '\n'.join(current_content),
            "total_pages": total_pages,
            "current_page": page,
            "page_size": page_size,
            "total_paragraphs": len(paragraphs)
        }
