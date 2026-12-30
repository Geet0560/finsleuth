from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

from app.data.sec_client import SecClient
from app.schemas import ResearchRequest, ResearchReport
from app.research import run_research

app = FastAPI(
    title="FinSleuth API",
    version="0.1.0",
    description="Evidence-grounded public-company filing research prototype.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0"}


@app.get("/companies/{ticker}")
def company_lookup(ticker: str):
    try:
        sec = SecClient()
        company = sec.resolve_company(ticker)
        filings = sec.recent_filings(company, ["10-K", "10-Q"], 5)
        return {"company": company, "filings": filings}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"SEC lookup failed: {type(exc).__name__}") from exc


@app.post("/research", response_model=ResearchReport)
def research(payload: ResearchRequest):
    try:
        return run_research(payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Research request failed: {type(exc).__name__}") from exc


@app.post("/research/markdown", response_class=PlainTextResponse)
def research_markdown(payload: ResearchRequest):
    report = research(payload)
    return report.to_markdown()
