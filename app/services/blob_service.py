"""Blob Storage service module.

Handles reading user access data from JSON and interacting with
Azure Blob Storage using Managed Identity credentials.
"""

import json
import logging
from typing import Any

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from azure.storage.blob import ContainerClient

import config

logger = logging.getLogger(__name__)

# Cache credentials to reuse across requests
_credential = None


def _get_credential():
    """Get Azure credential, preferring ManagedIdentityCredential in production."""
    global _credential
    if _credential is None:
        try:
            _credential = ManagedIdentityCredential()
        except Exception:
            logger.info("ManagedIdentityCredential unavailable, falling back to DefaultAzureCredential")
            _credential = DefaultAzureCredential()
    return _credential


def load_blob_access_list() -> list[dict[str, str]]:
    """Load the blob access configuration from JSON file."""
    with open(config.BLOB_ACCESS_JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def get_user_containers(user_id: str) -> list[dict[str, str]]:
    """Return containers accessible by the given user_id.

    Args:
        user_id: The authenticated user's principal name (email/UPN).

    Returns:
        List of container access entries for the user.
    """
    all_entries = load_blob_access_list()
    return [
        entry for entry in all_entries
        if entry.get("user_id", "").lower() == user_id.lower()
    ]


def _get_container_client(storage_account: str, container_name: str) -> ContainerClient:
    """Create a ContainerClient for the specified storage account and container."""
    account_url = f"https://{storage_account}.blob.core.windows.net"
    credential = _get_credential()
    return ContainerClient(
        account_url=account_url,
        container_name=container_name,
        credential=credential,
    )


def list_first_level(storage_account: str, container_name: str) -> list[dict[str, Any]]:
    """List the first-level blobs and virtual directories in a container.

    Args:
        storage_account: The storage account name.
        container_name: The container name.

    Returns:
        List of dicts with keys: name, type ('file' or 'folder'), size.
    """
    container_client = _get_container_client(storage_account, container_name)
    items: list[dict[str, Any]] = []

    for item in container_client.walk_blobs(delimiter="/"):
        if hasattr(item, "prefix"):
            # Virtual directory (folder)
            items.append({
                "name": item.prefix.rstrip("/"),
                "type": "folder",
                "size": None,
            })
        else:
            # Blob (file)
            items.append({
                "name": item.name,
                "type": "file",
                "size": item.size,
            })

    logger.info(
        "Listed first-level items: storage_account=%s, container=%s, count=%d",
        storage_account, container_name, len(items),
    )
    return items


def upload_blob(
    storage_account: str,
    container_name: str,
    blob_name: str,
    data: bytes,
    content_type: str | None = None,
) -> dict[str, str]:
    """Upload a blob to the specified container.

    Args:
        storage_account: The storage account name.
        container_name: The container name.
        blob_name: The name for the blob.
        data: The file content as bytes.
        content_type: Optional MIME type.

    Returns:
        Dict with upload result info.
    """
    container_client = _get_container_client(storage_account, container_name)
    blob_client = container_client.get_blob_client(blob_name)

    kwargs: dict[str, Any] = {"overwrite": True}
    if content_type:
        from azure.storage.blob import ContentSettings
        kwargs["content_settings"] = ContentSettings(content_type=content_type)

    blob_client.upload_blob(data, **kwargs)

    logger.info(
        "Uploaded blob: storage_account=%s, container=%s, blob=%s, size=%d",
        storage_account, container_name, blob_name, len(data),
    )
    return {
        "blob_name": blob_name,
        "storage_account": storage_account,
        "container_name": container_name,
        "size": len(data),
    }


def validate_user_access(user_id: str, storage_account: str, container_name: str) -> bool:
    """Check if a user has access to a specific storage account + container."""
    containers = get_user_containers(user_id)
    return any(
        c.get("storage_account") == storage_account and c.get("container_name") == container_name
        for c in containers
    )
