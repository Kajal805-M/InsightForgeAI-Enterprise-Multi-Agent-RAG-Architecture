from types import SimpleNamespace
from unittest.mock import patch

from app.services import analytics_service, report_service


def test_analytics_returns_computed_data_when_gemini_is_unavailable(tmp_path):
    dataset = tmp_path / "sales.csv"
    dataset.write_text("date,sales,cost\n2026-01-01,10,4\n2026-01-02,20,8\n", encoding="utf-8")

    with patch.object(analytics_service.chat_service, "get_llm", side_effect=RuntimeError("503 UNAVAILABLE")):
        result = analytics_service.analyze_dataset(str(dataset), "CSV")

    assert result["total_rows"] == 2
    assert len(result["trend"]["labels"]) == 2
    assert "temporarily unavailable" in result["insights"]


def test_report_creates_pdf_when_gemini_is_unavailable(tmp_path):
    document = SimpleNamespace(filename="sales.csv", file_path="unused", file_type="CSV")
    stats = {
        "total_rows": 2,
        "total_columns": 2,
        "missing_values": {"sales": 0},
        "summary_statistics": {"sales": {"mean": 15}},
        "trend": {},
    }

    with patch.object(report_service, "REPORT_DIR", str(tmp_path)), \
         patch.object(report_service.analytics_service, "analyze_dataset", return_value=stats), \
         patch.object(report_service.rag_service, "search_context", return_value=[]), \
         patch.object(report_service.chat_service, "get_llm", side_effect=RuntimeError("503 UNAVAILABLE")):
        result = report_service.generate_business_report(document)

    pdf_path = tmp_path / f"{result['report_id']}.pdf"
    assert pdf_path.read_bytes().startswith(b"%PDF")
    assert "computed statistics only" in result["markdown_content"]
