import os


# Azure Application Insights
APPLICATIONINSIGHTS_CONNECTION_STRING = os.environ.get(
    "APPLICATIONINSIGHTS_CONNECTION_STRING", ""
)

# Easy Auth header names
HEADER_PRINCIPAL_NAME = "X-MS-CLIENT-PRINCIPAL-NAME"
HEADER_PRINCIPAL_ID = "X-MS-CLIENT-PRINCIPAL-ID"
HEADER_PRINCIPAL = "X-MS-CLIENT-PRINCIPAL"
HEADER_PRINCIPAL_IDP = "X-MS-CLIENT-PRINCIPAL-IDP"

# Blob access data file path (relative to app root)
BLOB_ACCESS_JSON_PATH = os.environ.get(
    "BLOB_ACCESS_JSON_PATH",
    os.path.join(os.path.dirname(__file__), "data", "blob_access.json"),
)

# App settings
APP_NAME = "Azure Blob Upload Sample"
