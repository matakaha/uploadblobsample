"""Pytest configuration and shared fixtures."""

import base64
import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

# Ensure app directory is in sys.path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

# Patch BLOB_ACCESS_JSON_PATH before importing app modules
SAMPLE_BLOB_ACCESS = [
    {
        "user_id": "testuser@example.com",
        "subscription_id": "00000000-0000-0000-0000-000000000000",
        "resource_group": "rg-uploadsampleapp",
        "storage_account": "matakahablobupload001",
        "container_name": "containerA",
    },
    {
        "user_id": "testuser@example.com",
        "subscription_id": "00000000-0000-0000-0000-000000000000",
        "resource_group": "rg-uploadsampleapp",
        "storage_account": "matakahablobupload001",
        "container_name": "containerB",
    },
    {
        "user_id": "testuser@example.com",
        "subscription_id": "00000000-0000-0000-0000-000000000000",
        "resource_group": "rg-uploadsampleapp",
        "storage_account": "matakahablobupload002",
        "container_name": "containerA",
    },
    {
        "user_id": "otheruser@example.com",
        "subscription_id": "00000000-0000-0000-0000-000000000000",
        "resource_group": "rg-uploadsampleapp",
        "storage_account": "matakahablobupload002",
        "container_name": "containerB",
    },
]


@pytest.fixture(autouse=True)
def _set_blob_access_json(tmp_path, monkeypatch):
    """Write sample blob_access.json and set the config path."""
    json_file = tmp_path / "blob_access.json"
    json_file.write_text(json.dumps(SAMPLE_BLOB_ACCESS), encoding="utf-8")
    monkeypatch.setattr("config.BLOB_ACCESS_JSON_PATH", str(json_file))


@pytest.fixture()
def client():
    """Create a FastAPI TestClient."""
    from main import app
    return TestClient(app)


@pytest.fixture()
def auth_headers():
    """Return Easy Auth headers for testuser@example.com."""
    principal_data = {
        "auth_typ": "aad",
        "claims": [
            {"typ": "preferred_username", "val": "testuser@example.com"},
            {"typ": "oid", "val": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"},
        ],
        "name_typ": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress",
        "role_typ": "http://schemas.microsoft.com/ws/2008/06/identity/claims/role",
    }
    encoded = base64.b64encode(json.dumps(principal_data).encode()).decode()
    return {
        "X-MS-CLIENT-PRINCIPAL-NAME": "testuser@example.com",
        "X-MS-CLIENT-PRINCIPAL-ID": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        "X-MS-CLIENT-PRINCIPAL": encoded,
    }
