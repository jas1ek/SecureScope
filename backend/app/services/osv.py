
import re
from urllib.parse import quote

import httpx
from cvss import CVSS3, CVSS4


OSV_URL = "https://api.osv.dev/v1/querybatch"
OSV_DETAILS_URL = "https://api.osv.dev/v1/vulns"

MAX_PACKAGES = 30

REQUIREMENT_PATTERN = re.compile(
    r"^([A-Za-z0-9][A-Za-z0-9._-]*)=="
    r"([A-Za-z0-9][A-Za-z0-9._+!-]*)$"
)


def parse_requirements(content: str) -> list[tuple[str, str]]:
    packages = []

    for raw_line in content.splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#"):
            continue

        match = REQUIREMENT_PATTERN.fullmatch(line)

        if not match:
            raise ValueError(
                f"Unsupported requirement: {line[:100]}. "
                "Use package==version."
            )

        packages.append((match.group(1), match.group(2)))

        if len(packages) > MAX_PACKAGES:
            raise ValueError(
                f"Maximum {MAX_PACKAGES} packages allowed."
            )

    if not packages:
        raise ValueError("No pinned dependencies found.")

    return packages


def classify_cvss_score(score: float | None) -> str:
    if score is None or not 0 <= score <= 10:
        return "UNKNOWN"

    if score >= 9.0:
        return "CRITICAL"

    if score >= 7.0:
        return "HIGH"

    if score >= 4.0:
        return "MEDIUM"

    if score > 0:
        return "LOW"

    return "UNKNOWN"


def extract_cvss_score(vulnerability: dict) -> float | None:
    entries = vulnerability.get("severity", [])

    if not isinstance(entries, list):
        return None

    scores = []

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        cvss_type = entry.get("type")
        value = entry.get("score")

        if not isinstance(value, str):
            continue

        try:
            if (
                cvss_type == "CVSS_V3"
                and value.startswith(("CVSS:3.0/", "CVSS:3.1/"))
            ):
                score = float(CVSS3(value).scores()[0])

            elif (
                cvss_type == "CVSS_V4"
                and value.startswith("CVSS:4.0/")
            ):
                score = float(CVSS4(value).scores()[0])

            elif cvss_type in ("CVSS_V3", "CVSS_V4"):
                score = float(value)

            else:
                continue

            if 0 <= score <= 10:
                scores.append(score)

        except (ValueError, TypeError, KeyError):
            continue

    return max(scores) if scores else None


def analyze_requirements(
    packages: list[tuple[str, str]],
) -> list[dict]:
    queries = [
        {
            "package": {
                "name": name,
                "ecosystem": "PyPI",
            },
            "version": version,
        }
        for name, version in packages
    ]

    findings = []
    details_cache = {}

    with httpx.Client(timeout=15.0) as client:
        response = client.post(
            OSV_URL,
            json={"queries": queries},
        )
        response.raise_for_status()
        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("Invalid OSV response.")

        results = data.get("results")

        if not isinstance(results, list):
            raise ValueError("Invalid OSV response.")

        if len(results) != len(packages):
            raise ValueError("Incomplete OSV response.")

        for (name, version), result in zip(packages, results):
            if not isinstance(result, dict):
                raise ValueError("Invalid OSV result.")

            vulnerabilities = result.get("vulns", [])

            if not isinstance(vulnerabilities, list):
                raise ValueError("Invalid OSV vulnerabilities.")

            for vulnerability in vulnerabilities:
                if not isinstance(vulnerability, dict):
                    continue

                vulnerability_id = vulnerability.get("id")

                if not isinstance(vulnerability_id, str):
                    continue

                if vulnerability_id not in details_cache:
                    encoded_id = quote(vulnerability_id, safe="")

                    details_response = client.get(
                        f"{OSV_DETAILS_URL}/{encoded_id}"
                    )
                    details_response.raise_for_status()

                    details = details_response.json()

                    if not isinstance(details, dict):
                        raise ValueError(
                            "Invalid OSV vulnerability details."
                        )

                    details_cache[vulnerability_id] = (
                        extract_cvss_score(details)
                    )

                score = details_cache[vulnerability_id]

                findings.append({
                    "id": vulnerability_id,
                    "package": name,
                    "version": version,
                    "severity": classify_cvss_score(score),
                })

    return findings
