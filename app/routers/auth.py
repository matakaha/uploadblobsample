"""Authentication router — extracts user info from Easy Auth headers."""

import base64
import json
import logging

from fastapi import APIRouter, Request

from config import HEADER_PRINCIPAL, HEADER_PRINCIPAL_ID, HEADER_PRINCIPAL_NAME

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/user")
async def get_user(request: Request):
    """Return the authenticated user's information from Easy Auth headers."""
    user_name = request.headers.get(HEADER_PRINCIPAL_NAME, "")
    user_id = request.headers.get(HEADER_PRINCIPAL_ID, "")

    claims = []
    principal_header = request.headers.get(HEADER_PRINCIPAL, "")
    if principal_header:
        try:
            decoded = base64.b64decode(principal_header)
            principal_data = json.loads(decoded)
            claims = principal_data.get("claims", [])
        except Exception:
            logger.warning("Failed to decode X-MS-CLIENT-PRINCIPAL header")

    logger.info("User authenticated: name=%s, id=%s", user_name, user_id)

    return {
        "user_name": user_name,
        "user_id": user_id,
        "claims": claims,
    }
