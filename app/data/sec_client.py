import re
import threading
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.config import Settings, get_settings
from app.data.cache import JsonCache
from app.schemas import Company, Filing

SEC_DATA = "https://data.sec.gov"
SEC_ARCHIVES = "https://www.sec.gov/Archives/edgar/data"
TICKER_MAP_URL = "https://www.sec.gov/files/company_tickers.json"
_REQUEST_LOCK = threading.Lock()
_LAST_REQUEST = 0.0


class SecClient:
    def __init__(self, settings: Settings | None = None, session: requests.Session | None = None):
        self.settings = settings or get_settings()
        email = self.settings.sec_contact_email.strip()
        if not email or email.lower() == "you@example.com" or "@" not in email:
            raise ValueError("Set SEC_CONTACT_EMAIL to a real contact email in .env before using SEC data.")
        self.session = session or requests.Session()
        self.session.headers.update({
            "User-Agent": f"FinSleuth/0.1 contact: {email}",
            "Accept-Encoding": "gzip, deflate",
            "Accept": "application/json, text/html;q=0.9",
        })
        retry = Retry(
            total=4,
            backoff_factor=1,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            respect_retry_after_header=True,
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.cache = JsonCache(self.settings.cache_path)
    def _pace(self) -> None:
        global _LAST_REQUEST
        with _REQUEST_LOCK:
            wait = self.settings.sec_request_interval - (time.monotonic() - _LAST_REQUEST)
            if wait > 0:
                time.sleep(wait)
            _LAST_REQUEST = time.monotonic()

    def _get_bytes(self, url: str, accept: str = "application/json") -> bytes:
        if not url.startswith(("https://data.sec.gov/", "https://www.sec.gov/")):
            raise ValueError("SEC client only permits requests to SEC data and archive hosts.")
        self._pace()
        response = self.session.get(url, headers={"Accept": accept}, timeout=(5, 30))
        response.raise_for_status()
        return response.content

    def get_json(self, url: str) -> dict[str, Any]:
        cached = self.cache.get(url)
        if cached is not None:
            return cached
        payload = self._get_bytes(url)
        import json

        data = json.loads(payload)
        self.cache.set(url, data)
        return data

    def get_text(self, url: str) -> str:
        cached = self.cache.get(f"text:{url}")
        if cached is not None:
            return cached
        content = self._get_bytes(url, "text/html, text/plain;q=0.9")
        text = content.decode("utf-8", errors="replace")
        self.cache.set(f"text:{url}", text)
        return text

    def resolve_company(self, ticker_or_name: str) -> Company:
        data = self.get_json(TICKER_MAP_URL)
        query = ticker_or_name.strip().casefold()
        records = data.values() if isinstance(data, dict) else data
        candidates = []
        for record in records:
            ticker = str(record.get("ticker", "")).upper()
            name = str(record.get("title", ""))
            if ticker.casefold() == query or name.casefold() == query:
                candidates.append(record)
        if not candidates:
            raise LookupError(f"No SEC-listed company found for {ticker_or_name!r}.")
        result = candidates[0]
        return Company(cik=f"{int(result['cik_str']):010d}", name=result["title"], ticker=result["ticker"])

    def submissions(self, company: Company) -> dict[str, Any]:
        return self.get_json(f"{SEC_DATA}/submissions/CIK{company.cik}.json")

    def recent_filings(self, company: Company, forms: list[str], limit: int) -> list[Filing]:
        submissions = self.submissions(company)
        recent = submissions.get("filings", {}).get("recent", {})
        records: list[Filing] = []
        for index, form in enumerate(recent.get("form", [])):
            if form not in forms:
                continue
            accession = recent["accessionNumber"][index]
            document = recent["primaryDocument"][index]
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", document):
                continue
            accession_path = accession.replace("-", "")
            if not re.fullmatch(r"\d{18}", accession_path):
                continue
            records.append(Filing(
                cik=company.cik,
                accession_number=accession,
                form=form,
                filing_date=recent["filingDate"][index],
                period_end=recent.get("reportDate", [None] * (index + 1))[index],
                primary_document=document,
                source_url=f"{SEC_ARCHIVES}/{int(company.cik)}/{accession_path}/{document}",
            ))
            if len(records) >= limit:
                break
        return records

    def company_facts(self, company: Company) -> dict[str, Any]:
        return self.get_json(f"{SEC_DATA}/api/xbrl/companyfacts/CIK{company.cik}.json")
