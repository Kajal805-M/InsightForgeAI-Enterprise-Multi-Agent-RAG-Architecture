import os
import pandas as pd
from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
)
from app.core.exceptions import AppException


def _load_table(file_path: str, file_type: str) -> List[Document]:
    """Keep nearby table rows together so embedding a dataset needs fewer requests."""
    df = pd.read_csv(file_path) if file_type == "CSV" else pd.read_excel(file_path)
    columns = [str(column) for column in df.columns]
    header = f"Dataset columns in order: {' | '.join(columns)}\n"
    documents: List[Document] = []
    rows: list[str] = []
    row_start = 1
    length = len(header)

    for row_number, values in enumerate(df.itertuples(index=False, name=None), start=1):
        line = f"Row {row_number}: " + " | ".join(
            "" if pd.isna(value) else str(value)
            for value in values
        ) + "\n"
        if rows and length + len(line) > 4000:
            documents.append(Document(
                page_content=header + "".join(rows),
                metadata={"source": file_path, "row_start": row_start, "row_end": row_number - 1},
            ))
            rows = []
            row_start = row_number
            length = len(header)
        rows.append(line)
        length += len(line)

    documents.append(Document(
        page_content=header + "".join(rows),
        metadata={"source": file_path, "row_start": row_start, "row_end": len(df)},
    ))
    return documents

def load_document(file_path: str, file_type: str) -> List[Document]:
    """
    Selects the appropriate LangChain Document Loader based on file type.
    """
    if not os.path.exists(file_path):
        raise AppException(message=f"File not found: {file_path}", status_code=404)

    file_type = file_type.upper()
    
    try:
        if file_type == "PDF":
            loader = PyPDFLoader(file_path)
            return loader.load()
        elif file_type == "DOCX":
            loader = Docx2txtLoader(file_path)
            return loader.load()
        elif file_type == "TXT":
            loader = TextLoader(file_path)
            return loader.load()
        elif file_type == "CSV":
            return _load_table(file_path, file_type)
        elif file_type == "XLSX":
            return _load_table(file_path, file_type)
        else:
            raise AppException(message=f"Unsupported document loader type: {file_type}")

    except Exception as e:
        raise AppException(message=f"Failed to load document: {str(e)}", status_code=500)
