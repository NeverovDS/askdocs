def test_register_login_and_use_token(client) -> None:
    r = client.post(
        "/v1/auth/register", json={"email": "a@example.com", "password": "secret-pass-1"}
    )
    assert r.status_code == 201
    assert "password" not in r.json() and "password_hash" not in r.json()

    token = client.post(
        "/v1/auth/login", json={"email": "a@example.com", "password": "secret-pass-1"}
    ).json()["access_token"]
    r = client.get("/v1/collections", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_duplicate_registration_conflicts(client) -> None:
    client.post("/v1/auth/register", json={"email": "dup@example.com", "password": "secret-pass-1"})
    r = client.post(
        "/v1/auth/register", json={"email": "dup@example.com", "password": "secret-pass-1"}
    )
    assert r.status_code == 409


def test_wrong_password_and_missing_user_both_401(client) -> None:
    client.post("/v1/auth/register", json={"email": "b@example.com", "password": "secret-pass-1"})
    assert (
        client.post(
            "/v1/auth/login", json={"email": "b@example.com", "password": "nope"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/v1/auth/login", json={"email": "ghost@example.com", "password": "x"}
        ).status_code
        == 401
    )


def test_protected_endpoint_requires_token(client) -> None:
    assert client.get("/v1/collections").status_code == 401


def test_short_password_is_rejected(client) -> None:
    r = client.post("/v1/auth/register", json={"email": "c@example.com", "password": "short"})
    assert r.status_code == 422


def test_collection_crud(client, auth_headers) -> None:
    created = client.post("/v1/collections", json={"name": "KB"}, headers=auth_headers)
    assert created.status_code == 201
    cid = created.json()["id"]
    assert created.json()["embedding_model"]  # stamped from config

    assert len(client.get("/v1/collections", headers=auth_headers).json()) == 1
    assert client.get(f"/v1/collections/{cid}", headers=auth_headers).json()["documents"] == []
    assert client.delete(f"/v1/collections/{cid}", headers=auth_headers).status_code == 204
    assert client.get(f"/v1/collections/{cid}", headers=auth_headers).status_code == 404


def test_duplicate_collection_name_conflicts(client, auth_headers) -> None:
    client.post("/v1/collections", json={"name": "same"}, headers=auth_headers)
    r = client.post("/v1/collections", json={"name": "same"}, headers=auth_headers)
    assert r.status_code == 409


def test_cannot_access_another_users_collection(client, auth_headers) -> None:
    cid = client.post("/v1/collections", json={"name": "mine"}, headers=auth_headers).json()["id"]

    client.post("/v1/auth/register", json={"email": "eve@example.com", "password": "secret-pass-1"})
    eve_token = client.post(
        "/v1/auth/login", json={"email": "eve@example.com", "password": "secret-pass-1"}
    ).json()["access_token"]
    eve = {"Authorization": f"Bearer {eve_token}"}

    # A foreign collection is indistinguishable from a missing one: 404, never 403.
    assert client.get(f"/v1/collections/{cid}", headers=eve).status_code == 404
    assert client.delete(f"/v1/collections/{cid}", headers=eve).status_code == 404
    assert (
        client.post(f"/v1/collections/{cid}/search", json={"query": "x"}, headers=eve).status_code
        == 404
    )
