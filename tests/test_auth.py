EMAIL = "bhumika@example.com"
PASSWORD = "correct-horse-battery"


def register(client, email=EMAIL, password=PASSWORD):
    return client.post(
        "/auth/register", json={"email": email, "password": password}
    )


def login(client, email=EMAIL, password=PASSWORD):
    return client.post(
        "/auth/login", json={"email": email, "password": password}
    )


def test_register_creates_user(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == EMAIL
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email_conflicts(client):
    assert register(client).status_code == 201
    response = register(client)
    assert response.status_code == 409


def test_register_rejects_short_password(client):
    response = register(client, password="short")
    assert response.status_code == 422


def test_login_and_me(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"

    me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me.status_code == 200
    assert me.json()["email"] == EMAIL


def test_login_wrong_password(client):
    register(client)
    response = login(client, password="wrong-password")
    assert response.status_code == 401


def test_login_unknown_email(client):
    response = login(client, email="nobody@example.com")
    assert response.status_code == 401


def test_me_without_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_invalid_token(client):
    response = client.get(
        "/auth/me", headers={"Authorization": "Bearer not-a-token"}
    )
    assert response.status_code == 401
