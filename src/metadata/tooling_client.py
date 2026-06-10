def tooling_query(
    sf,
    soql
):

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

    response = sf.session.get(
        url,
        headers=headers,
        params={"q": soql}
    )

    response.raise_for_status()

    return response.json()