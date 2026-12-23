from tests.conftest import auth_headers


def seed(client, headers):
    acme = client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]
    globex = client.post(
        "/companies", json={"name": "Globex"}, headers=headers
    ).json()["id"]
    rows = [
        {"company_id": acme, "role_title": "SWE Intern",
         "status": "applied", "source": "LinkedIn",
         "applied_date": "2026-12-20", "deadline": "2027-01-10"},
        {"company_id": acme, "role_title": "Data Intern",
         "status": "saved", "source": "Referral",
         "deadline": "2027-01-05"},
        {"company_id": globex, "role_title": "Backend Intern",
         "status": "applied", "source": "LinkedIn",
         "applied_date": "2026-12-22", "deadline": "2027-01-20"},
    ]
    for row in rows:
        assert client.post(
            "/applications", json=row, headers=headers
        ).status_code == 201
    return acme, globex


def test_filter_by_status_and_source(client):
    headers = auth_headers(client)
    seed(client, headers)
    applied = client.get(
        "/applications", params={"status": "applied"}, headers=headers
    ).json()
    assert applied["total"] == 2
    linkedin = client.get(
        "/applications", params={"source": "LinkedIn"}, headers=headers
    ).json()
    assert linkedin["total"] == 2
    both = client.get(
        "/applications",
        params={"status": "applied", "source": "Referral"},
        headers=headers,
    ).json()
    assert both["total"] == 0


def test_filter_by_company_and_date_range(client):
    headers = auth_headers(client)
    acme, _ = seed(client, headers)
    by_company = client.get(
        "/applications", params={"company_id": acme}, headers=headers
    ).json()
    assert by_company["total"] == 2
    recent = client.get(
        "/applications",
        params={"applied_from": "2026-12-21"},
        headers=headers,
    ).json()
    assert recent["total"] == 1
    assert recent["items"][0]["role_title"] == "Backend Intern"


def test_search_matches_role_and_company(client):
    headers = auth_headers(client)
    seed(client, headers)
    by_role = client.get(
        "/applications", params={"search": "data"}, headers=headers
    ).json()
    assert by_role["total"] == 1
    by_company = client.get(
        "/applications", params={"search": "globex"}, headers=headers
    ).json()
    assert by_company["total"] == 1
    assert by_company["items"][0]["role_title"] == "Backend Intern"


def test_sort_by_deadline_and_pagination(client):
    headers = auth_headers(client)
    seed(client, headers)
    page = client.get(
        "/applications",
        params={"sort": "deadline", "limit": 2, "offset": 0},
        headers=headers,
    ).json()
    assert page["total"] == 3
    assert [i["role_title"] for i in page["items"]] == [
        "Data Intern",
        "SWE Intern",
    ]
    page2 = client.get(
        "/applications",
        params={"sort": "deadline", "limit": 2, "offset": 2},
        headers=headers,
    ).json()
    assert [i["role_title"] for i in page2["items"]] == ["Backend Intern"]


def test_status_pipeline_and_history(client):
    headers = auth_headers(client)
    company_id = client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]
    application_id = client.post(
        "/applications",
        json={"company_id": company_id, "role_title": "SWE Intern"},
        headers=headers,
    ).json()["id"]

    for next_status in ["applied", "screening", "interview", "offer"]:
        response = client.patch(
            f"/applications/{application_id}/status",
            json={"status": next_status},
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == next_status

    history = client.get(
        f"/applications/{application_id}/history", headers=headers
    ).json()
    assert [e["new_status"] for e in history] == [
        "saved",
        "applied",
        "screening",
        "interview",
        "offer",
    ]
    assert history[0]["old_status"] is None


def test_illegal_transition_rejected(client):
    headers = auth_headers(client)
    company_id = client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]
    application_id = client.post(
        "/applications",
        json={"company_id": company_id, "role_title": "SWE Intern"},
        headers=headers,
    ).json()["id"]

    response = client.patch(
        f"/applications/{application_id}/status",
        json={"status": "offer"},
        headers=headers,
    )
    assert response.status_code == 422
    # Status is unchanged after a rejected transition.
    current = client.get(
        f"/applications/{application_id}", headers=headers
    ).json()
    assert current["status"] == "saved"


def test_rejected_can_reopen(client):
    headers = auth_headers(client)
    company_id = client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]
    application_id = client.post(
        "/applications",
        json={
            "company_id": company_id,
            "role_title": "SWE Intern",
            "status": "applied",
        },
        headers=headers,
    ).json()["id"]
    assert client.patch(
        f"/applications/{application_id}/status",
        json={"status": "rejected"},
        headers=headers,
    ).status_code == 200
    assert client.patch(
        f"/applications/{application_id}/status",
        json={"status": "saved"},
        headers=headers,
    ).status_code == 200
