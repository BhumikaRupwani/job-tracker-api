from tests.conftest import auth_headers


def setup_application(client, headers):
    company_id = client.post(
        "/companies", json={"name": "Acme"}, headers=headers
    ).json()["id"]
    application_id = client.post(
        "/applications",
        json={"company_id": company_id, "role_title": "SWE Intern"},
        headers=headers,
    ).json()["id"]
    return company_id, application_id


def test_contacts_crud_and_isolation(client):
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    company_id, _ = setup_application(client, owner)

    created = client.post(
        f"/companies/{company_id}/contacts",
        json={"name": "Priya Sharma", "role": "Recruiter",
              "email": "priya@acme.example"},
        headers=owner,
    )
    assert created.status_code == 201
    contact_id = created.json()["id"]

    listed = client.get(
        f"/companies/{company_id}/contacts", headers=owner
    ).json()
    assert [c["name"] for c in listed] == ["Priya Sharma"]

    # Other users cannot see or delete the contact, nor list via company.
    assert client.get(
        f"/companies/{company_id}/contacts", headers=other
    ).status_code == 404
    assert client.delete(
        f"/contacts/{contact_id}", headers=other
    ).status_code == 404

    assert client.delete(
        f"/contacts/{contact_id}", headers=owner
    ).status_code == 204


def test_reminders_due_filter_and_done(client):
    headers = auth_headers(client)
    _, application_id = setup_application(client, headers)

    first = client.post(
        f"/applications/{application_id}/reminders",
        json={"remind_at": "2026-12-24T09:00:00Z",
              "message": "Follow up with recruiter"},
        headers=headers,
    )
    assert first.status_code == 201
    client.post(
        f"/applications/{application_id}/reminders",
        json={"remind_at": "2027-01-15T09:00:00Z",
              "message": "Check application status"},
        headers=headers,
    )

    due = client.get(
        "/reminders",
        params={"due_before": "2026-12-31T00:00:00Z"},
        headers=headers,
    ).json()
    assert [r["message"] for r in due] == ["Follow up with recruiter"]

    reminder_id = first.json()["id"]
    done = client.patch(
        f"/reminders/{reminder_id}",
        json={"done": True},
        headers=headers,
    )
    assert done.json()["done"] is True

    # Done reminders are hidden unless explicitly included.
    remaining = client.get("/reminders", headers=headers).json()
    assert [r["message"] for r in remaining] == [
        "Check application status"
    ]
    everything = client.get(
        "/reminders", params={"include_done": True}, headers=headers
    ).json()
    assert len(everything) == 2
