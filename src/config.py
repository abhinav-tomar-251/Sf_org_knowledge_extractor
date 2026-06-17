from dotenv import load_dotenv
import os

load_dotenv()

# -----------------------------
# COMMON
# -----------------------------

AUTH_METHOD = os.getenv(
    "AUTH_METHOD",
    "PASSWORD"
)

# -----------------------------
# PROCESS EXTRACTION
# -----------------------------

EXTRACT_FIELD_HISTORY = os.getenv(
    "EXTRACT_FIELD_HISTORY",
    "true"
).lower() in ("true", "1", "yes")

FIELD_HISTORY_LIMIT = int(os.getenv(
    "FIELD_HISTORY_LIMIT",
    "5000"
))


# -----------------------------
# PASSWORD AUTH
# -----------------------------

SF_USERNAME = os.getenv(
    "SF_USERNAME"
)

SF_PASSWORD = os.getenv(
    "SF_PASSWORD"
)

SF_SECURITY_TOKEN = os.getenv(
    "SF_SECURITY_TOKEN"
)

SF_DOMAIN = os.getenv(
    "SF_DOMAIN",
    "login"
)

# -----------------------------
# JWT AUTH
# -----------------------------

SF_CLIENT_ID = os.getenv(
    "SF_CLIENT_ID"
)

SF_LOGIN_URL = os.getenv(
    "SF_LOGIN_URL"
)

SF_PRIVATE_KEY = os.getenv(
    "SF_PRIVATE_KEY"
)