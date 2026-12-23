from tests.conftest import auth_headers


def create_company(client, headers, name="Acme"):
    return client.post(
        "/companies", json={"name": name}, headers=headers
    )


def test_company_crud(client):
    headers = auth_headers(client)
    created = create_company(client, headers)
    assert created.status_code == 201
    company_id = created.json()["id"]

    listed = client.get("/companies", headers=headers)
    assert [c["name"] for c in listed.json()] == ["Acme"]

    updated = client.patch(
        f"/companies/{company_id}",
        json={"location": "Remote"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["location"] == "Remote"
    assert updated.json()["name"] == "Acme"

    deleted = client.delete(
        f"/companies/{company_id}", headers=headers
    )
    assert deleted.status_code == 204
    assert (
        client.get(f"/companies/{company_id}", headers=headers).status_code
        == 404
    )


def test_companies_require_auth(client):
    assert client.get("/companies").status_code == 401
    assert client.post("/companies", json={"name": "X"}).status_code == 401


def test_company_isolation_between_users(client):
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    company_id = create_company(client, owner).json()["id"]

    assert client.get("/companies", headers=other).json() == []
    assert (
        client.get(f"/companies/{company_id}", headers=other).status_code
        == 404
    )
    assert (
        client.patch(
            f"/companies/{company_id}",
            json={"name": "Hijacked"},
            headers=other,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/companies/{company_id}", headers=other
        ).status_code
        == 404
    )
