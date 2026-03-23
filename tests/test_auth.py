"""Tests for auth router — Easy Auth header parsing."""

import base64
import json


class TestGetUser:
    def test_returns_user_info(self, client, auth_headers):
        res = client.get("/api/user", headers=auth_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["user_name"] == "testuser@example.com"
        assert data["user_id"] == "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        assert len(data["claims"]) > 0

    def test_no_auth_headers_returns_empty(self, client):
        res = client.get("/api/user")
        assert res.status_code == 200
        data = res.json()
        assert data["user_name"] == ""
        assert data["user_id"] == ""

    def test_invalid_principal_header(self, client):
        headers = {
            "X-MS-CLIENT-PRINCIPAL-NAME": "user@test.com",
            "X-MS-CLIENT-PRINCIPAL-ID": "some-id",
            "X-MS-CLIENT-PRINCIPAL": "not-valid-base64!!!",
        }
        res = client.get("/api/user", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["user_name"] == "user@test.com"
        assert data["claims"] == []

    def test_valid_base64_principal(self, client):
        principal = {"auth_typ": "aad", "claims": [{"typ": "email", "val": "a@b.com"}]}
        encoded = base64.b64encode(json.dumps(principal).encode()).decode()
        headers = {
            "X-MS-CLIENT-PRINCIPAL-NAME": "a@b.com",
            "X-MS-CLIENT-PRINCIPAL-ID": "id123",
            "X-MS-CLIENT-PRINCIPAL": encoded,
        }
        res = client.get("/api/user", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert len(data["claims"]) == 1
        assert data["claims"][0]["val"] == "a@b.com"
