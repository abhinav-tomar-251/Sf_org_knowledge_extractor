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


def refresh_sf_session(sf):
    """
    Renews the access token via JWT and updates the active Salesforce client session.
    """
    if AUTH_METHOD.upper() == "JWT":
        try:
            print("Refreshing Salesforce session via JWT...")
            from src.auth.jwt_auth import get_access_token
            auth = get_access_token()
            sf.session_id = auth["access_token"]
            # Update the authorization headers for subsequent REST calls
            sf.headers.update({"Authorization": f"Bearer {sf.session_id}"})
            print("Session refreshed successfully.")
            return True
        except Exception as e:
            print(f"Failed to refresh session: {e}")
            return False
    return False