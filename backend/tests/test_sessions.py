"""Refresh-token rotation, reuse detection and logout."""

from tests.helpers import API, bearer, register_and_login


def refresh(client, refresh_token: str):
    return client.post(f"{API}/auth/refresh", json={"refresh_token": refresh_token})


def test_refresh_issues_new_pair_and_rotates_refresh_token(client):
    tokens = register_and_login(client)

    response = refresh(client, tokens["refresh_token"])

    assert response.status_code == 200
    new_tokens = response.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]
    me = client.get(f"{API}/users/me", headers=bearer(new_tokens["access_token"]))
    assert me.status_code == 200


def test_replaying_a_rotated_refresh_token_revokes_the_whole_session_family(client):
    tokens = register_and_login(client)
    rotated = refresh(client, tokens["refresh_token"]).json()

    replay = refresh(client, tokens["refresh_token"])

    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "INVALID_REFRESH_TOKEN"
    # The legitimate-looking newer token is now dead too, so a thief gains nothing.
    assert refresh(client, rotated["refresh_token"]).status_code == 401


def test_logout_prevents_further_refresh(client):
    tokens = register_and_login(client)

    logout = client.post(f"{API}/auth/logout", json={"refresh_token": tokens["refresh_token"]})

    assert logout.status_code == 204
    assert refresh(client, tokens["refresh_token"]).status_code == 401


def test_logout_only_ends_that_session(client):
    first = register_and_login(client)
    second = client.post(
        f"{API}/auth/login", json={"email": "jane@example.com", "password": "Sup3rSecret"}
    ).json()

    client.post(f"{API}/auth/logout", json={"refresh_token": first["refresh_token"]})

    assert refresh(client, second["refresh_token"]).status_code == 200


def test_unknown_refresh_token_is_rejected(client):
    assert refresh(client, "definitely-not-a-real-token").status_code == 401
