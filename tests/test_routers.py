"""Tests for blob and container API endpoints."""

from io import BytesIO
from unittest.mock import MagicMock, patch


class TestListContainers:
    def test_returns_containers_for_auth_user(self, client, auth_headers):
        res = client.get("/api/containers", headers=auth_headers)
        assert res.status_code == 200
        data = res.json()
        assert len(data["containers"]) == 3
        names = [c["display_name"] for c in data["containers"]]
        assert "matakahablobupload001 / containerA" in names

    def test_401_without_auth(self, client):
        res = client.get("/api/containers")
        assert res.status_code == 401


class TestListContainerContents:
    @patch("routers.blob.list_first_level")
    def test_returns_items(self, mock_list, client, auth_headers):
        mock_list.return_value = [
            {"name": "file1.txt", "type": "file", "size": 1024},
            {"name": "folder1", "type": "folder", "size": None},
        ]
        res = client.get(
            "/api/containers/matakahablobupload001/containerA/list",
            headers=auth_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert len(data["items"]) == 2

    def test_403_for_unauthorized_container(self, client, auth_headers):
        res = client.get(
            "/api/containers/matakahablobupload002/containerB/list",
            headers=auth_headers,
        )
        assert res.status_code == 403

    def test_401_without_auth(self, client):
        res = client.get("/api/containers/matakahablobupload001/containerA/list")
        assert res.status_code == 401


class TestUploadFiles:
    @patch("routers.blob.upload_blob")
    def test_upload_single_file(self, mock_upload, client, auth_headers):
        mock_upload.return_value = {
            "blob_name": "test.txt",
            "storage_account": "matakahablobupload001",
            "container_name": "containerA",
            "size": 11,
        }
        files = [("files", ("test.txt", BytesIO(b"hello world"), "text/plain"))]
        res = client.post(
            "/api/upload/matakahablobupload001/containerA",
            headers=auth_headers,
            files=files,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["total_uploaded"] == 1
        assert data["total_errors"] == 0

    @patch("routers.blob.upload_blob")
    def test_upload_multiple_files(self, mock_upload, client, auth_headers):
        mock_upload.side_effect = [
            {"blob_name": "a.txt", "storage_account": "s", "container_name": "c", "size": 5},
            {"blob_name": "b.txt", "storage_account": "s", "container_name": "c", "size": 6},
        ]
        files = [
            ("files", ("a.txt", BytesIO(b"aaaaa"), "text/plain")),
            ("files", ("b.txt", BytesIO(b"bbbbbb"), "text/plain")),
        ]
        res = client.post(
            "/api/upload/matakahablobupload001/containerA",
            headers=auth_headers,
            files=files,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["total_uploaded"] == 2

    def test_403_for_unauthorized_container(self, client, auth_headers):
        files = [("files", ("test.txt", BytesIO(b"data"), "text/plain"))]
        res = client.post(
            "/api/upload/matakahablobupload002/containerB",
            headers=auth_headers,
            files=files,
        )
        assert res.status_code == 403

    def test_401_without_auth(self, client):
        files = [("files", ("test.txt", BytesIO(b"data"), "text/plain"))]
        res = client.post(
            "/api/upload/matakahablobupload001/containerA",
            files=files,
        )
        assert res.status_code == 401

    @patch("routers.blob.upload_blob")
    def test_upload_with_error(self, mock_upload, client, auth_headers):
        mock_upload.side_effect = Exception("Storage unavailable")
        files = [("files", ("test.txt", BytesIO(b"data"), "text/plain"))]
        res = client.post(
            "/api/upload/matakahablobupload001/containerA",
            headers=auth_headers,
            files=files,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["total_uploaded"] == 0
        assert data["total_errors"] == 1
