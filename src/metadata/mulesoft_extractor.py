import os
import requests
from src.utils.file_utils import save_json

def export_mulesoft_metadata(output_folder):
    """
    Connects to MuleSoft Anypoint Platform API and extracts active environments and applications.
    """
    username = os.getenv("MULESOFT_USERNAME")
    password = os.getenv("MULESOFT_PASSWORD")
    org_id = os.getenv("MULESOFT_ORG_ID")

    if not all([username, password, org_id]):
        print("MuleSoft credentials missing from .env. Skipping MuleSoft extraction.")
        return

    mule_folder = output_folder / "mulesoft"
    mule_folder.mkdir(exist_ok=True)

    print("Extracting MuleSoft Anypoint configurations...")

    # Step 1: Login to get Access Token
    login_url = "https://anypoint.mulesoft.com/accounts/login"
    login_payload = {
        "username": username,
        "password": password
    }

    try:
        login_res = requests.post(login_url, json=login_payload)
        login_res.raise_for_status()
        access_token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}
    except Exception as e:
        print(f"Failed to authenticate with MuleSoft Anypoint: {e}")
        return

    # Step 2: Get Environments
    environments = []
    try:
        env_url = f"https://anypoint.mulesoft.com/accounts/api/organizations/{org_id}/environments"
        env_res = requests.get(env_url, headers=headers)
        env_res.raise_for_status()
        environments = env_res.json().get("data", [])
        save_json(mule_folder / "environments.json", environments)
        print(f"Downloaded {len(environments)} MuleSoft Environments")
    except Exception as e:
        print(f"Failed to download MuleSoft Environments: {e}")

    # Step 3: Get Deployed CloudHub Applications per Environment
    all_apps = []
    for env in environments:
        env_id = env.get("id")
        env_name = env.get("name")
        try:
            env_headers = headers.copy()
            env_headers.update({
                "X-ANYPNT-ENV-ID": env_id,
                "X-ANYPNT-ORG-ID": org_id
            })
            # Fetch applications in environment
            apps_url = "https://anypoint.mulesoft.com/cloudhub/api/v2/applications"
            apps_res = requests.get(apps_url, headers=env_headers)
            apps_res.raise_for_status()
            apps = apps_res.json()
            for app in apps:
                app["environmentName"] = env_name
                all_apps.append(app)
        except Exception as e:
            print(f"Failed to download MuleSoft applications in environment {env_name}: {e}")

    save_json(mule_folder / "deployed_applications.json", all_apps)
    print(f"Downloaded {len(all_apps)} total deployed MuleSoft applications across all environments")