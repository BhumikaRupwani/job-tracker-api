from tests.conftest import auth_headers


def setup_company(client, headers):
    return client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]


def create_application(client, headers, company_id, **extra):
    payload = {"company_id": company_id, "role_title": "SWE Intern"}
    payload.update(extra)
    return client.post("/applications", json=payload, headers=headers)


def test_application_crud(client):
    headers = auth_headers(client)
    company_id = setup_company(client, headers)

    created = create_application(
        client, headers, company_id, status="applied",
        applied_date="2026-12-23",
    )
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "applied"
    assert body["applied_date"] == "2026-12-23"
    application_id = body["id"]

    listed = client.get("/applications", headers=headers)
    assert listed.json()["total"] == 1
    assert len(listed.json()["items"]) == 1

    updated = client.patch(
        f"/applications/{application_id}",
        json={"status": "screening"},
        headers=headers,
    )
    assert updated.json()["status"] == "screening"

    assert (
        client.delete(
            f"/applications/{application_id}", headers=headers
        ).status_code
        == 204
    )
    assert client.get("/applications", headers=headers).json()["items"] == []


def test_application_defaults_to_saved(client):
    headers = auth_headers(client)
    company_id = setup_company(client, headers)
    created = create_application(client, headers, company_id)
    assert created.json()["status"] == "saved"


def test_application_requires_owned_company(client):
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    company_id = setup_company(client, owner)

    # Another user's company, and a non-existent company, both 404.
    assert create_application(client, other, company_id).status_code == 404
    assert create_application(client, owner, 9999).status_code == 404


def test_application_isolation_between_users(client):
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    company_id = setup_company(client, owner)
    application_id = create_application(
        client, owner, company_id
    ).json()["id"]

    assert client.get("/applications", headers=other).json()["items"] == []
    assert (
        client.get(
            f"/applications/{application_id}", headers=other
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/applications/{application_id}", headers=other
        ).status_code
        == 404
    )
