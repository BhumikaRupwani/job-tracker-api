from tests.conftest import auth_headers


def test_not_found_error_shape(client):
    headers = auth_headers(client)
    response = client.get("/companies/9999", headers=headers)
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"] == "Company not found"


def test_validation_error_shape(client):
    response = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "short"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    fields = {f["field"] for f in body["error"]["details"]["fields"]}
    assert fields == {"email", "password"}


def test_unauthorized_error_shape(client):
    response = client.get("/applications")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_request_id_header(client):
    response = client.get("/health")
    assert response.headers.get("X-Request-ID")
    echoed = client.get(
        "/health", headers={"X-Request-ID": "test-123"}
    )
    assert echoed.headers["X-Request-ID"] == "test-123"
