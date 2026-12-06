
import httpx
import pytest

from app.services.osv import (
    analyze_requirements,
    classify_cvss_score,
    extract_cvss_score,
)


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (9.8, "CRITICAL"),
        (7.5, "HIGH"),
        (5.3, "MEDIUM"),
        (2.1, "LOW"),
        (None, "UNKNOWN"),
    ],
)
def test_cvss_classification(score, expected):
    assert classify_cvss_score(score) == expected


def test_extract_cvss_v3_vector():
    vulnerability = {
        "severity": [
            {
                "type": "CVSS_V3",
                "score": (
                    "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/"
                    "S:U/C:H/I:H/A:H"
                ),
            }
        ]
    }

    assert extract_cvss_score(vulnerability) == 9.8


def test_extract_cvss_missing_score():
    assert extract_cvss_score({"severity": []}) is None


def test_osv_enriches_findings_with_cvss(monkeypatch):
    def handler(request):
        if request.method == "POST":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "vulns": [
                                {"id": "GHSA-test-1234"}
                            ]
                        }
                    ]
                },
            )

        assert request.method == "GET"
        assert (
            request.url.path
            == "/v1/vulns/GHSA-test-1234"
        )

        return httpx.Response(
            200,
            json={
                "id": "GHSA-test-1234",
                "severity": [
                    {
                        "type": "CVSS_V3",
                        "score": (
                            "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/"
                            "S:U/C:H/I:H/A:H"
                        ),
                    }
                ],
            },
        )

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", mock_client)

    findings = analyze_requirements([
        ("urllib3", "1.26.5")
    ])

    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
