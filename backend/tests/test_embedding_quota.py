from unittest.mock import patch

from langchain_core.embeddings import Embeddings

from app.core.embeddings import QuotaAwareEmbeddings


class IntermittentEmbeddings(Embeddings):
    def __init__(self):
        self.calls = 0

    def embed_documents(self, texts):
        self.calls += 1
        if self.calls == 2:
            raise RuntimeError("429 RESOURCE_EXHAUSTED. Please retry in 0.1s.")
        return [[float(len(text))] for text in texts]

    def embed_query(self, text):
        return [float(len(text))]


def test_embedding_batches_resume_after_temporary_quota_limit():
    delegate = IntermittentEmbeddings()
    embeddings = QuotaAwareEmbeddings(delegate, batch_size=2)

    with patch("app.core.embeddings.time.sleep") as sleep:
        vectors = embeddings.embed_documents(["a", "bb", "ccc", "dddd"])

    assert vectors == [[1.0], [2.0], [3.0], [4.0]]
    assert delegate.calls == 3
    sleep.assert_called_once()
