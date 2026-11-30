import os
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from app.core.config import settings
from app.core.embeddings import QuotaAwareEmbeddings

# Initialize Google Generative AI embeddings
# A separate collection keeps vectors from retired embedding models isolated.
embeddings = QuotaAwareEmbeddings(GoogleGenerativeAIEmbeddings(
    model=settings.EMBEDDING_MODEL,
    google_api_key=settings.GEMINI_API_KEY
))

# Ensure the Chroma DB directory exists
os.makedirs(settings.CHROMA_DB_DIR, exist_ok=True)

# Initialize Chroma vector store
vector_store = Chroma(
    collection_name=settings.CHROMA_COLLECTION_NAME,
    embedding_function=embeddings,
    persist_directory=settings.CHROMA_DB_DIR
)

def get_vector_store() -> Chroma:
    """
    Returns the singleton Chroma vector store instance.
    """
    return vector_store
