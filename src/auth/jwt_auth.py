import jwt
import time
import requests

from pathlib import Path
from src.config import *

def get_access_token():

    private_key = Path(
        SF_PRIVATE_KEY
    ).read_text()

    payload = {

        "iss": SF_CLIENT_ID,

        "sub": SF_USERNAME,

        "aud": SF_LOGIN_URL,

        "exp": int(time.time()) + 300
    }

    assertion = jwt.encode(
        payload,
        private_key,
        algorithm="RS256"
    )

    response = requests.post(
        f"{SF_LOGIN_URL}/services/oauth2/token",

        data={

            "grant_type":
            "urn:ietf:params:oauth:grant-type:jwt-bearer",

            "assertion": assertion
        }
    )

    print(response.status_code, response.text)

    response.raise_for_status()

    return response.json()