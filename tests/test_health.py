def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Job Application Tracker API"
    assert body["docs"] == "/docs"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_database_url_normalisation():
    from app.config import Settings

    neon = Settings(
        database_url="postgresql://user:pass@host/db?sslmode=require"
    )
    assert neon.database_url.startswith("postgresql+psycopg://")
    legacy = Settings(database_url="postgres://user:pass@host/db")
    assert legacy.database_url.startswith("postgresql+psycopg://")
