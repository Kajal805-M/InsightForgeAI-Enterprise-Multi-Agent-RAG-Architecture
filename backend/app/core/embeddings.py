import logging
import re
import time

from langchain_core.embeddings import Embeddings


logger = logging.getLogger(__name__)


class QuotaAwareEmbeddings(Embeddings):
    """Send small batches and wait when Gemini supplies a quota retry time."""

    def __init__(self, delegate: Embeddings, batch_size: int = 10) -> None:
        self.delegate = delegate
        self.batch_size = batch_size

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start:start + self.batch_size]
            for attempt in range(4):
                try:
                    vectors.extend(self.delegate.embed_documents(batch))
                    break
                except Exception as exc:
                    message = str(exc)
                    match = re.search(r"retry in\s+([\d.]+)s", message, re.IGNORECASE)
                    if "RESOURCE_EXHAUSTED" not in message or not match or attempt == 3:
                        raise
                    delay = min(float(match.group(1)) + 2, 65)
                    logger.warning("Embedding quota reached; waiting %.1f seconds before retry", delay)
                    time.sleep(delay)
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.delegate.embed_query(text)
