from sqlalchemy import select
from uuid import UUID

from app.models import AuditLog, User, Voter
from app.services.passwords import hash_password, verify_password


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def register_voter(client, voter_identifier="DEMO-2026-001"):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        headers={"X-CSRF-Token": token},
        json={
            "full_name": "Amanat Demo Voter",
            "email": f"{voter_identifier.lower()}@example.test",
            "password": "correct-horse-battery-2026",
            "voter_identifier": voter_identifier,
            "privacy_policy_accepted": True,
        },
    )
    return response


def login(client, email, password):
    token = csrf(client)
    return client.post(
        "/api/v1/auth/login",
        headers={"X-CSRF-Token": token},
        json={"email": email, "password": password},
    )


def test_argon2id_password_hash_is_not_plaintext():
    encoded = hash_password("correct-horse-battery-2026")
    assert encoded != "correct-horse-battery-2026"
    assert encoded.startswith("$argon2id$")
    assert verify_password("correct-horse-battery-2026", encoded)
    assert not verify_password("wrong-password", encoded)


def test_registration_requires_csrf_and_creates_pending_voter(client, db_session_factory):
    payload = {
        "full_name": "Test Voter",
        "email": "test@example.test",
        "password": "correct-horse-battery-2026",
        "voter_identifier": "DEMO-2026-101",
        "privacy_policy_accepted": True,
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 403

    token = csrf(client)
    response = client.post("/api/v1/auth/register", headers={"X-CSRF-Token": token}, json={**payload, "role": "admin"})
    assert response.status_code == 201, response.text
    assert response.json()["user"]["role"] == "voter"
    assert "csrf_token" in response.json()

    with db_session_factory() as db:
        user = db.scalar(select(User).where(User.email == "test@example.test"))
        assert user is not None
        assert user.role == "voter"
        assert user.password_hash.startswith("$argon2id$")
        voter = db.scalar(select(Voter).where(Voter.user_id == user.id))
        assert voter is not None
        assert voter.status == "pending"
        assert db.scalar(select(AuditLog).where(AuditLog.action == "voter.registration_submitted")) is not None


def test_login_cookie_me_and_voter_status(client):
    registration = register_voter(client)
    assert registration.status_code == 201, registration.text

    denied = client.get("/api/v1/auth/me")
    assert denied.status_code == 401

    response = login(client, "demo-2026-001@example.test", "correct-horse-battery-2026")
    assert response.status_code == 200, response.text
    assert response.json()["user"]["role"] == "voter"
    assert "amanat_access" in client.cookies

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "demo-2026-001@example.test"

    voter_record = client.get("/api/v1/voters/me")
    assert voter_record.status_code == 200
    assert voter_record.json()["voter"]["status"] == "pending"


def test_public_registration_cannot_assign_privileged_role(client):
    response = register_voter(client, "DEMO-2026-777")
    assert response.status_code == 201, response.text
    assert response.json()["user"]["role"] == "voter"


def test_admin_can_review_pending_voter_but_voter_cannot(client, db_session_factory):
    response = register_voter(client, "DEMO-2026-202")
    assert response.status_code == 201, response.text
    voter_id = response.json()["user"]["id"]

    with db_session_factory() as db:
        voter = db.scalar(select(Voter).where(Voter.user_id == UUID(voter_id)))
        assert voter is not None
        registration_id = str(voter.id)
        db.add(User(
            full_name="Test Administrator",
            email="admin@example.test",
            password_hash=hash_password("admin-password-long-2026"),
            role="admin",
        ))
        db.commit()

    # The regular voter session has no admin privileges.
    assert login(client, "demo-2026-202@example.test", "correct-horse-battery-2026").status_code == 200
    forbidden = client.get("/api/v1/admin/summary")
    assert forbidden.status_code == 403
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)})

    assert login(client, "admin@example.test", "admin-password-long-2026").status_code == 200
    summary = client.get("/api/v1/admin/summary")
    assert summary.status_code == 200
    assert summary.json()["pending_voters"] == 1

    queue = client.get("/api/v1/admin/voters?status=pending")
    assert queue.status_code == 200
    assert len(queue.json()["items"]) == 1

    token = csrf(client)
    approved = client.post(
        f"/api/v1/admin/voters/{registration_id}/decision",
        headers={"X-CSRF-Token": token},
        json={"decision": "approve"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert client.get("/api/v1/admin/summary").json()["approved_voters"] == 1


def test_reject_requires_a_reason(client, db_session_factory):
    response = register_voter(client, "DEMO-2026-303")
    assert response.status_code == 201
    with db_session_factory() as db:
        db.add(User(full_name="Admin", email="admin2@example.test", password_hash=hash_password("admin-password-long-2026"), role="admin"))
        db.commit()
    assert login(client, "admin2@example.test", "admin-password-long-2026").status_code == 200
    voter = client.get("/api/v1/admin/voters?status=pending").json()["items"][0]
    response = client.post(
        f"/api/v1/admin/voters/{voter['voter_id']}/decision",
        headers={"X-CSRF-Token": csrf(client)},
        json={"decision": "reject"},
    )
    assert response.status_code == 422


def test_login_is_throttled_after_five_failed_attempts(client):
    register = register_voter(client, "DEMO-2026-404")
    assert register.status_code == 201
    for _ in range(5):
        response = login(client, "demo-2026-404@example.test", "wrong-password-123")
        assert response.status_code == 401
    blocked = login(client, "demo-2026-404@example.test", "correct-horse-battery-2026")
    assert blocked.status_code == 429


def test_duplicate_voter_identifier_is_rejected(client):
    first = register_voter(client, "DEMO-2026-505")
    assert first.status_code == 201
    second = register_voter(client, "DEMO-2026-505")
    assert second.status_code == 409


def test_logout_revokes_server_side_session(client):
    assert register_voter(client, "DEMO-2026-606").status_code == 201
    assert login(client, "demo-2026-606@example.test", "correct-horse-battery-2026").status_code == 200
    old_access_cookie = client.cookies.get("amanat_access")
    assert old_access_cookie
    logout_response = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)})
    assert logout_response.status_code == 200
    # Even if a copied access cookie is replayed, the server-side session is revoked.
    client.cookies.set("amanat_access", old_access_cookie, path="/")
    assert client.get("/api/v1/auth/me").status_code == 401


def test_auditor_role_is_separate_from_admin(client, db_session_factory):
    with db_session_factory() as db:
        db.add(User(
            full_name="Independent Auditor",
            email="auditor@example.test",
            password_hash=hash_password("auditor-password-long-2026"),
            role="auditor",
        ))
        db.commit()
    assert login(client, "auditor@example.test", "auditor-password-long-2026").status_code == 200
    assert client.get("/api/v1/auditor/profile").status_code == 200
    assert client.get("/api/v1/admin/summary").status_code == 403


def test_registration_requires_privacy_policy_acceptance(client):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        headers={"X-CSRF-Token": token},
        json={
            "full_name": "No Consent User",
            "email": "no-consent@example.test",
            "password": "correct-horse-battery-2026",
            "voter_identifier": "DEMO-2026-707",
            "privacy_policy_accepted": False,
        },
    )
    assert response.status_code == 400
