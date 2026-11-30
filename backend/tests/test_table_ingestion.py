from app.rag.loaders import load_document
from app.rag.splitter import split_documents


def test_large_csv_keeps_all_rows_in_fewer_embedding_chunks(tmp_path):
    path = tmp_path / "sales.csv"
    path.write_text(
        "order_id,product,amount\n"
        + "".join(f"{number},Product {number},12.50\n" for number in range(1, 1001)),
        encoding="utf-8",
    )

    documents = load_document(str(path), "CSV")
    chunks = split_documents(documents, {"file_type": "CSV", "document_id": 1})

    assert len(chunks) < 100
    assert chunks[0].metadata["row_start"] == 1
    assert chunks[-1].metadata["row_end"] == 1000
    assert "Row 1:" in chunks[0].page_content
    assert "Row 1000:" in chunks[-1].page_content
