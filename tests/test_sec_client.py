import pytest

from app.config import Settings
from app.data.sec_client import SecClient
from app.schemas import ResearchRequest


def test_sec_requires_contact_email(tmp_path):
    settings = Settings(sec_contact_email="you@example.com", cache_dir=tmp_path)
    with pytest.raises(ValueError, match="SEC_CONTACT_EMAIL"):
        SecClient(settings)


def test_sec_client_rejects_non_sec_urls(tmp_path):
    settings = Settings(sec_contact_email="analyst@example.org", cache_dir=tmp_path)
    client = SecClient(settings)
    with pytest.raises(ValueError, match="only permits"):
        client.get_json("https://example.com/unsafe")


def test_research_request_accepts_a_company_name():
    request = ResearchRequest(ticker="Berkshire Hathaway Inc.", question="Summarize financial trends.")
    assert request.ticker == "BERKSHIRE HATHAWAY INC."
