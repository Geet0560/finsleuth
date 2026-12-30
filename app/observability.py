import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)
_TRACE_LOCK = threading.Lock()


def append_trace(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, separators=(",", ":"), ensure_ascii=True)
    with _TRACE_LOCK, path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def trace_record(
    run_id: str,
    ticker: str,
    cik: str,
    elapsed_ms: float,
    filing_count: int,
    evidence_count: int,
    retrieved_count: int,
    metric_count: int,
    warning_count: int,
) -> dict:
    return {
        "run_id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pipeline_version": "0.1.0",
        "ticker": ticker,
        "cik": cik,
        "elapsed_ms": round(elapsed_ms, 2),
        "filing_count": filing_count,
        "evidence_count": evidence_count,
        "retrieved_count": retrieved_count,
        "metric_count": metric_count,
        "warning_count": warning_count,
    }
