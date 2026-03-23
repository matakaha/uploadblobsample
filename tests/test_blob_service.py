"""Tests for blob_service — JSON loading, user filtering, access validation."""

import json

from services.blob_service import get_user_containers, load_blob_access_list, validate_user_access


class TestLoadBlobAccessList:
    def test_loads_all_entries(self):
        entries = load_blob_access_list()
        assert len(entries) == 4  # conftest.py defines 4 entries

    def test_entries_have_required_keys(self):
        entries = load_blob_access_list()
        required_keys = {"user_id", "subscription_id", "resource_group", "storage_account", "container_name"}
        for entry in entries:
            assert required_keys.issubset(entry.keys())


class TestGetUserContainers:
    def test_returns_user_containers(self):
        containers = get_user_containers("testuser@example.com")
        assert len(containers) == 3

    def test_case_insensitive_match(self):
        containers = get_user_containers("TestUser@Example.COM")
        assert len(containers) == 3

    def test_unknown_user_returns_empty(self):
        containers = get_user_containers("nobody@example.com")
        assert len(containers) == 0

    def test_other_user_gets_own_containers(self):
        containers = get_user_containers("otheruser@example.com")
        assert len(containers) == 1
        assert containers[0]["container_name"] == "containerB"


class TestValidateUserAccess:
    def test_valid_access(self):
        assert validate_user_access(
            "testuser@example.com", "matakahablobupload001", "containerA"
        ) is True

    def test_invalid_access_wrong_container(self):
        assert validate_user_access(
            "testuser@example.com", "matakahablobupload002", "containerB"
        ) is False

    def test_invalid_access_wrong_user(self):
        assert validate_user_access(
            "nobody@example.com", "matakahablobupload001", "containerA"
        ) is False

    def test_other_user_valid_access(self):
        assert validate_user_access(
            "otheruser@example.com", "matakahablobupload002", "containerB"
        ) is True
