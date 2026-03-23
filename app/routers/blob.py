"""Blob operations router — container listing, blob listing, file upload."""

import base64
import json
import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, UploadFile, File

from config import HEADER_PRINCIPAL, HEADER_PRINCIPAL_NAME
from services.blob_service import (
    get_user_containers,
    list_first_level,
    upload_blob,
    validate_user_access,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["blob"])


def _get_user_id(request: Request) -> str:
    """Extract user UPN from Easy Auth claims, raise 401 if missing.

    X-MS-CLIENT-PRINCIPAL-NAME may return a display name instead of UPN
    depending on the Entra ID configuration. This function decodes the
    X-MS-CLIENT-PRINCIPAL header to find the preferred_username or
    http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress claim.
    """
    # Try to extract UPN from X-MS-CLIENT-PRINCIPAL claims
    principal_header = request.headers.get(HEADER_PRINCIPAL, "")
    if principal_header:
        try:
            decoded = base64.b64decode(principal_header)
            principal_data = json.loads(decoded)
            claims = principal_data.get("claims", [])
            # Look for preferred_username or email claim (UPN)
            for claim in claims:
                if claim.get("typ") in (
                    "preferred_username",
                    "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress",
                    "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/upn",
                ):
                    val = claim.get("val", "")
                    if val:
                        logger.info("Resolved user UPN from claims: %s", val)
                        return val
        except Exception:
            logger.warning("Failed to decode X-MS-CLIENT-PRINCIPAL header")

    # Fallback to X-MS-CLIENT-PRINCIPAL-NAME
    user_id = request.headers.get(HEADER_PRINCIPAL_NAME, "")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_id


@router.get("/containers")
async def list_containers(request: Request):
    """Return the list of containers accessible by the authenticated user."""
    user_id = _get_user_id(request)
    containers = get_user_containers(user_id)

    logger.info("Listed containers for user=%s, count=%d", user_id, len(containers))

    return {
        "containers": [
            {
                "storage_account": c["storage_account"],
                "container_name": c["container_name"],
                "resource_group": c["resource_group"],
                "display_name": f"{c['storage_account']} / {c['container_name']}",
            }
            for c in containers
        ]
    }


@router.get("/containers/{storage_account}/{container_name}/list")
async def list_container_contents(
    storage_account: str,
    container_name: str,
    request: Request,
):
    """List first-level blobs and folders in the specified container."""
    user_id = _get_user_id(request)

    if not validate_user_access(user_id, storage_account, container_name):
        raise HTTPException(status_code=403, detail="Access denied to this container")

    try:
        items = list_first_level(storage_account, container_name)
    except Exception as e:
        logger.error(
            "Failed to list container: storage_account=%s, container=%s, error=%s",
            storage_account, container_name, str(e),
        )
        raise HTTPException(status_code=500, detail="Failed to list container contents")

    logger.info(
        "Container listing: user=%s, storage_account=%s, container=%s, items=%d",
        user_id, storage_account, container_name, len(items),
    )

    return {"items": items}


@router.post("/upload/{storage_account}/{container_name}")
async def upload_files(
    storage_account: str,
    container_name: str,
    request: Request,
    files: Annotated[list[UploadFile], File(description="Files to upload")],
):
    """Upload one or more files to the specified container."""
    user_id = _get_user_id(request)

    if not validate_user_access(user_id, storage_account, container_name):
        raise HTTPException(status_code=403, detail="Access denied to this container")

    results = []
    errors = []

    for file in files:
        try:
            content = await file.read()
            result = upload_blob(
                storage_account=storage_account,
                container_name=container_name,
                blob_name=file.filename,
                data=content,
                content_type=file.content_type,
            )
            results.append(result)
            logger.info(
                "File uploaded: user=%s, storage_account=%s, container=%s, file=%s, size=%d",
                user_id, storage_account, container_name, file.filename, len(content),
            )
        except Exception as e:
            logger.error(
                "Upload failed: user=%s, file=%s, error=%s",
                user_id, file.filename, str(e),
            )
            errors.append({"file_name": file.filename, "error": str(e)})

    return {
        "uploaded": results,
        "errors": errors,
        "total_uploaded": len(results),
        "total_errors": len(errors),
    }
