from datetime import date, timedelta

from tests.conftest import auth_headers


def make_application(client, headers, company_id, role, path,
                     applied_date=None):
    payload = {"company_id": company_id, "role_title": role}
    if applied_date:
        payload["applied_date"] = applied_date.isoformat()
    application_id = client.post(
        "/applications", json=payload, headers=headers
    ).json()["id"]
    for next_status in path:
        response = client.patch(
            f"/applications/{application_id}/status",
            json={"status": next_status},
            headers=headers,
        )
        assert response.status_code == 200
    return application_id


def seed(client, headers):
    company_id = client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]
    today = date.today()
    # 4 applied: one reached offer, one interview then rejected,
    # one screening, one still just applied. Plus one saved.
    make_application(client, headers, company_id, "A",
                     ["applied", "screening", "interview", "offer"],
                     today)
    make_application(client, headers, company_id, "B",
                     ["applied", "screening", "interview", "rejected"],
                     today)
    make_application(client, headers, company_id, "C",
                     ["applied", "screening"], today - timedelta(days=7))
    make_application(client, headers, company_id, "D",
                     ["applied"], today)
    make_application(client, headers, company_id, "E", [])


def test_overview(client):
    headers = auth_headers(client)
    seed(client, headers)
    overview = client.get("/stats/overview", headers=headers).json()
    assert overview["total_applications"] == 5
    assert overview["by_status"]["offer"] == 1
    assert overview["by_status"]["rejected"] == 1
    assert overview["by_status"]["screening"] == 1
    assert overview["by_status"]["applied"] == 1
    assert overview["by_status"]["saved"] == 1
    # 3 of 4 applied got a response; 2 of 4 reached interview.
    assert overview["response_rate"] == 0.75
    assert overview["interview_rate"] == 0.5
    weeks = overview["applications_last_4_weeks"]
    assert len(weeks) == 4
    assert sum(w["count"] for w in weeks) == 4
    assert weeks[-1]["count"] == 3


def test_funnel(client):
    headers = auth_headers(client)
    seed(client, headers)
    funnel = client.get("/stats/funnel", headers=headers).json()
    stages = {s["stage"]: s for s in funnel["stages"]}
    assert stages["applied"]["applications"] == 4
    assert stages["screening"]["applications"] == 3
    assert stages["interview"]["applications"] == 2
    assert stages["offer"]["applications"] == 1
    assert stages["screening"]["conversion_from_previous"] == 0.75
    assert stages["offer"]["conversion_from_previous"] == 0.5


def test_stats_empty_and_isolated(client):
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    seed(client, owner)
    overview = client.get("/stats/overview", headers=other).json()
    assert overview["total_applications"] == 0
    assert overview["response_rate"] == 0.0
