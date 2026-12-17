"""Email verification, password reset and role-based access."""

from tests.helpers import API, PASSWORD, bearer, login, make_admin, register_and_login


class TestEmailVerification:
    def test_unverified_user_has_limited_access_until_verified(self, client, emails):
        tokens = register_and_login(client)
        headers = bearer(tokens["access_token"])

        blocked = client.patch(f"{API}/users/me", json={"name": "New Name"}, headers=headers)
        assert blocked.status_code == 403
        assert blocked.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"

        token = emails.last_token_for("jane@example.com")
        assert client.post(f"{API}/auth/verify-email", json={"token": token}).status_code == 200

        allowed = client.patch(f"{API}/users/me", json={"name": "New Name"}, headers=headers)
        assert allowed.status_code == 200
        assert allowed.json()["name"] == "New Name"
        assert allowed.json()["email_verified"] is True

    def test_verification_link_is_single_use(self, client, emails):
        register_and_login(client)
        token = emails.last_token_for("jane@example.com")
        client.post(f"{API}/auth/verify-email", json={"token": token})

        response = client.post(f"{API}/auth/verify-email", json={"token": token})

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_OR_EXPIRED_TOKEN"

    def test_resending_invalidates_the_previous_link(self, client, emails):
        tokens = register_and_login(client)
        old_token = emails.last_token_for("jane@example.com")

        resend = client.post(
            f"{API}/auth/verify-email/resend", headers=bearer(tokens["access_token"])
        )

        assert resend.status_code == 202
        assert client.post(f"{API}/auth/verify-email", json={"token": old_token}).status_code == 400
        new_token = emails.last_token_for("jane@example.com")
        assert client.post(f"{API}/auth/verify-email", json={"token": new_token}).status_code == 200


class TestPasswordReset:
    def test_reset_changes_password_and_ends_existing_sessions(self, client, emails):
        tokens = register_and_login(client)
        forgot = client.post(f"{API}/auth/forgot-password", json={"email": "jane@example.com"})
        assert forgot.status_code == 202

        reset_token = emails.last_token_for("jane@example.com")

        reset = client.post(
            f"{API}/auth/reset-password",
            json={"token": reset_token, "new_password": "N3wPassword"},
        )

        assert reset.status_code == 204
        assert login(client, password=PASSWORD).status_code == 401
        assert login(client, password="N3wPassword").status_code == 200
        stale = client.post(f"{API}/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert stale.status_code == 401

    def test_unknown_email_gets_same_response_and_no_email(self, client, emails):
        response = client.post(f"{API}/auth/forgot-password", json={"email": "nobody@example.com"})

        assert response.status_code == 202
        assert emails.sent == []


class TestRoles:
    def test_regular_user_cannot_list_users(self, client):
        tokens = register_and_login(client)

        response = client.get(f"{API}/users", headers=bearer(tokens["access_token"]))

        assert response.status_code == 403

    def test_admin_can_list_users(self, client, emails):
        register_and_login(client, email="user@example.com")
        admin_tokens = register_and_login(client, email="admin@example.com")
        client.post(
            f"{API}/auth/verify-email", json={"token": emails.last_token_for("admin@example.com")}
        )
        make_admin("admin@example.com")

        response = client.get(f"{API}/users", headers=bearer(admin_tokens["access_token"]))

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 2
        assert {u["email"] for u in body["items"]} == {"user@example.com", "admin@example.com"}
