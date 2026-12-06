
import pytest

from app.routers import scans


def create_user_project(client, email):
    password = "SecureTestPassword123!"

    response = client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201

    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200

    headers = {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        )
    }

    response = client.post(
        "/projects",
        json={"name": "Statistics project"},
        headers=headers,
    )
    assert response.status_code == 201

    return headers, response.json()["id"]


def test_statistics_empty_project(client):
    headers, project_id = create_user_project(
        client, "stats-empty@example.com"
    )

    response = client.get(
        f"/projects/{project_id}/statistics",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()
    assert data["project_id"] == project_id
    assert data["total_scans"] == 0
    assert data["completed_scans"] == 0
    assert data["failed_scans"] == 0
    assert data["total_findings"] == 0
    assert all(
        count == 0
        for count in data["severity_counts"].values()
    )


def test_statistics_count_completed_scan(
    client, monkeypatch
):
    headers, project_id = create_user_project(
        client, "stats-completed@example.com"
    )

    def fake_analysis(packages):
        return [
            {
                "id": "GHSA-test-1234",
                "package": "urllib3",
                "version": "1.26.5",
                "severity": "HIGH",
            },
            {
                "id": "GHSA-test-5678",
                "package": "urllib3",
                "version": "1.26.5",
                "severity": "MEDIUM",
            },
        ]

    monkeypatch.setattr(
        scans, "analyze_requirements", fake_analysis
    )

    upload = client.post(
        f"/projects/{project_id}/scans",
        headers=headers,
        files={
            "file": (
                "requirements.txt",
                b"urllib3==1.26.5\n",
                "text/plain",
            )
        },
    )

    assert upload.status_code == 201

    response = client.get(
        f"/projects/{project_id}/statistics",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()
    assert data["total_scans"] == 1
    assert data["completed_scans"] == 1
    assert data["failed_scans"] == 0
    assert data["total_findings"] == 2
    assert data["severity_counts"]["HIGH"] == 1
    assert data["severity_counts"]["MEDIUM"] == 1


def test_statistics_reject_other_user(client):
    _, project_id = create_user_project(
        client, "stats-owner@example.com"
    )

    other_headers, _ = create_user_project(
        client, "stats-other@example.com"
    )

    response = client.get(
        f"/projects/{project_id}/statistics",
        headers=other_headers,
    )

    assert response.status_code == 404


def test_statistics_requires_authentication(client):
    response = client.get("/projects/1/statistics")
    assert response.status_code == 401
