from simple_salesforce import Salesforce

from src.config import AUTH_METHOD

from src.auth.password_auth import (
    connect_password_auth
)

from src.auth.jwt_auth import (
    get_access_token
)

def connect_salesforce():

    auth_method = AUTH_METHOD.upper()

    # ---------------------------------
    # PASSWORD AUTH
    # ---------------------------------

    if auth_method == "PASSWORD":

        print(
            "Using PASSWORD authentication"
        )

        return connect_password_auth()

    # ---------------------------------
    # JWT AUTH
    # ---------------------------------

    elif auth_method == "JWT":

        print(
            "Using JWT authentication"
        )

        auth = get_access_token()

        sf = Salesforce(
            instance_url=auth[
                "instance_url"
            ],
            session_id=auth[
                "access_token"
            ]
        )

        return sf

    # ---------------------------------
    # INVALID
    # ---------------------------------

    else:

        raise Exception(
            f"Unsupported auth method: "
            f"{AUTH_METHOD}"
        )