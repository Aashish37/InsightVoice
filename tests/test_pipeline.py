from app.config import Settings
from app.services.pipeline import ConversationPipeline
from app.services.nlp import ConversationAnalyzer


def test_analyzer_extracts_keywords_summary_and_actions():
    analyzer = ConversationAnalyzer(Settings(max_keywords=5, summary_sentences=2))
    text = (
        "The team reviewed the launch plan and customer feedback. "
        "We need to follow up with design by Friday. "
        "The launch plan depends on support readiness and clear pricing."
    )

    insights = analyzer.analyze(text, languages=["en"])

    assert insights.summary
    assert insights.keywords
    assert insights.action_items == ["We need to follow up with design by Friday."]
    assert insights.languages == ["en"]


def test_pipeline_processes_text_transcript_baseline(tmp_path):
    transcript = tmp_path / "meeting.txt"
    transcript.write_text(
        "Bonjour team. We need to confirm the project timeline by Monday.",
        encoding="utf-8",
    )

    response = ConversationPipeline(Settings()).process_file(transcript)

    assert "project timeline" in response.text
    assert response.engine == "baseline-text"
    assert response.fallback_used is True
    assert response.insights.summary
