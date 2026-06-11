import requests
from src.auth.salesforce_client import refresh_sf_session

def tooling_query(
    sf,
    soql
):
    """
    Executes a Tooling API query. Resilient to session timeouts by
    attempting a token refresh on 401 Unauthorized errors.
    """

    url = (
        f"{sf.base_url}"
        "tooling/query/"
    )

    headers = {
        "Authorization":
        f"Bearer {sf.session_id}",

        "Content-Type":
        "application/json"
    }

    # Initial Request
    response = sf.session.get(
        url,
        headers=headers,
        params={"q": soql}
    )

    # Catch session expiration on initial call
    if response.status_code == 401:
        if refresh_sf_session(sf):
            # Update header with fresh token and retry
            headers["Authorization"] = f"Bearer {sf.session_id}"
            response = sf.session.get(
                url,
                headers=headers,
                params={"q": soql}
            )

    response.raise_for_status()
    data = response.json()

    records = data.get("records", [])

    # Check if there are more pages of records to fetch
    while not data.get("done", True) and "nextRecordsUrl" in data:
        next_url = data["nextRecordsUrl"]
        # Extract the domain prefix from sf.base_url
        domain = sf.base_url.split("/services/data/")[0]
        full_next_url = f"{domain}{next_url}"

        # Paginated Request
        response = sf.session.get(
            full_next_url,
            headers=headers
        )

        # Catch session expiration on paginated calls
        if response.status_code == 401:
            if refresh_sf_session(sf):
                # Update header with fresh token and retry
                headers["Authorization"] = f"Bearer {sf.session_id}"
                response = sf.session.get(
                    full_next_url,
                    headers=headers
                )

        response.raise_for_status()
        data = response.json()
        records.extend(data.get("records", []))

    return {
        "records": records,
        "done": True,
        "totalSize": len(records)
    }