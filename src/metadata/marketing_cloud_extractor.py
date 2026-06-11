import os
import requests
from src.utils.file_utils import save_json

def export_marketing_cloud(output_folder):
    """
    Connects to the Marketing Cloud API and extracts Journeys and Data Extensions.
    """
    subdomain = os.getenv("MC_SUBDOMAIN")
    client_id = os.getenv("MC_CLIENT_ID")
    client_secret = os.getenv("MC_CLIENT_SECRET")

    if not all([subdomain, client_id, client_secret]):
        print("Marketing Cloud credentials missing from .env. Skipping Marketing Cloud extraction.")
        return

    mc_folder = output_folder / "marketing_cloud"
    mc_folder.mkdir(exist_ok=True)

    print("Extracting Marketing Cloud configurations...")

    # Step 1: Obtain Access Token
    auth_url = f"https://{subdomain}.auth.marketingcloudapis.com/v2/token"
    auth_payload = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret
    }

    try:
        auth_res = requests.post(auth_url, json=auth_payload)
        auth_res.raise_for_status()
        token_data = auth_res.json()
        access_token = token_data["access_token"]
        rest_url = token_data["rest_instance_url"].rstrip("/")
        headers = {"Authorization": f"Bearer {access_token}"}
    except Exception as e:
        print(f"Failed to authenticate with Marketing Cloud: {e}")
        return

    # Step 2: Extract Journeys (Interactions)
    try:
        journeys_url = f"{rest_url}/interaction/v1/interactions"
        journeys_res = requests.get(journeys_url, headers=headers)
        journeys_res.raise_for_status()
        journeys = journeys_res.json().get("items", [])
        save_json(mc_folder / "journeys.json", journeys)
        print(f"Downloaded {len(journeys)} Marketing Cloud Journeys")
    except Exception as e:
        print(f"Failed to download Marketing Cloud Journeys: {e}")

    # Step 3: Extract Data Extensions
    try:
        # Queries Marketing Cloud Data Extension schemas
        de_url = f"{rest_url}/data/v1/customobjectdata/key"  # Retrieves keys / details
        # Fallback to standard data extension REST describe list
        de_describe_url = f"{rest_url}/data/v1/customobjects"
        de_res = requests.get(de_describe_url, headers=headers)
        de_res.raise_for_status()
        data_extensions = de_res.json().get("items", [])
        save_json(mc_folder / "data_extensions.json", data_extensions)
        print(f"Downloaded {len(data_extensions)} Marketing Cloud Data Extensions")
    except Exception as e:
        print(f"Failed to download Marketing Cloud Data Extensions: {e}")