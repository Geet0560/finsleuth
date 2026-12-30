from app.finance.xbrl import normalize_company_facts
from app.schemas import Company


def test_normalizer_keeps_comparable_flow_periods_and_rejects_ytd():
    payload = {
        "facts": {
            "us-gaap": {
                "RevenueFromContractWithCustomerExcludingAssessedTax": {
                    "label": "Revenue",
                    "units": {
                        "USD": [
                            {
                                "form": "10-K", "accn": "0000000001-25-000001",
                                "filed": "2025-02-20", "start": "2024-01-01",
                                "end": "2024-12-31", "val": 100,
                            },
                            {
                                "form": "10-Q", "accn": "0000000001-25-000002",
                                "filed": "2025-05-01", "start": "2025-01-01",
                                "end": "2025-03-31", "val": 30,
                            },
                            {
                                "form": "10-Q", "accn": "0000000001-25-000003",
                                "filed": "2025-11-01", "start": "2025-01-01",
                                "end": "2025-09-30", "val": 80,
                            },
                        ]
                    },
                }
            }
        }
    }
    company = Company(cik="0000000001", name="Example Inc.", ticker="EXM")
    facts = normalize_company_facts(
        payload,
        company,
        {
            "0000000001-25-000001",
            "0000000001-25-000002",
            "0000000001-25-000003",
        },
    )
    assert {(fact.form, fact.period_end.isoformat()) for fact in facts} == {
        ("10-Q", "2025-03-31"),
        ("10-K", "2024-12-31"),
    }
