import uuid

from askdocs import security


def test_password_hash_roundtrip() -> None:
    h = security.hash_password("correct horse battery")

    assert h != "correct horse battery"
    assert security.verify_password("correct horse battery", h)
    assert not security.verify_password("wrong password", h)


def test_verify_password_rejects_corrupted_hash() -> None:
    # A malformed hash must return False, not raise (would otherwise be a 500 on login).
    assert not security.verify_password("whatever", "not-a-valid-argon2-hash")


def test_access_token_roundtrip() -> None:
    user_id = uuid.uuid4()

    token = security.create_access_token(user_id)

    assert security.decode_access_token(token) == user_id


def test_garbage_token_rejected() -> None:
    assert security.decode_access_token("not.a.token") is None
