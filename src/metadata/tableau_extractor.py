import os
import requests
import xml.etree.ElementTree as ET
from src.utils.file_utils import save_json

def export_tableau_metadata(output_folder):
    """
    Connects to Tableau Server/Cloud REST API and extracts Projects and Workbooks.
    """
    server_url = os.getenv("TABLEAU_SERVER_URL")
    site_name = os.getenv("TABLEAU_SITE_NAME")
    token_name = os.getenv("TABLEAU_TOKEN_NAME")
    token_value = os.getenv("TABLEAU_TOKEN_VALUE")

    if not all([server_url, site_name, token_name, token_value]):
        print("Tableau credentials missing from .env. Skipping Tableau extraction.")
        return

    tableau_folder = output_folder / "tableau"
    tableau_folder.mkdir(exist_ok=True)

    print("Extracting Tableau configurations...")

    # API version prefix
    api_version = "3.19"
    base_api = f"{server_url.rstrip('/')}/api/{api_version}"

    # Step 1: Sign In (Tableau Signin is SOAP/XML payload based)
    signin_url = f"{base_api}/auth/signin"
    signin_payload = f"""<tsRequest>
      <credentials personalAccessTokenName="{token_name}" personalAccessTokenValue="{token_value}">
        <site contentUrl="{site_name}" />
      </credentials>
    </tsRequest>"""

    try:
        res = requests.post(signin_url, data=signin_payload, headers={"Content-Type": "application/xml"})
        res.raise_for_status()
        
        # Parse XML response to retrieve credentials token and site ID
        root = ET.fromstring(res.text)
        ns = {"ts": "http://tableau.com/api"}
        
        token_el = root.find(".//ts:credentials", ns)
        site_el = root.find(".//ts:site", ns)
        
        auth_token = token_el.get("token")
        site_id = site_el.get("id")
        
        headers = {
            "X-Tableau-Auth": auth_token,
            "Accept": "application/json"
        }
    except Exception as e:
        print(f"Failed to authenticate with Tableau Server: {e}")
        return

    # Step 2: Extract Projects
    try:
        projects_url = f"{base_api}/sites/{site_id}/projects"
        proj_res = requests.get(projects_url, headers=headers)
        proj_res.raise_for_status()
        projects = proj_res.json().get("projects", {}).get("project", [])
        save_json(tableau_folder / "projects.json", projects)
        print(f"Downloaded {len(projects)} Tableau Projects")
    except Exception as e:
        print(f"Failed to download Tableau Projects: {e}")

    # Step 3: Extract Workbooks
    try:
        workbooks_url = f"{base_api}/sites/{site_id}/workbooks"
        wb_res = requests.get(workbooks_url, headers=headers)
        wb_res.raise_for_status()
        workbooks = wb_res.json().get("workbooks", {}).get("workbook", [])
        save_json(tableau_folder / "workbooks.json", workbooks)
        print(f"Downloaded {len(workbooks)} Tableau Workbooks")
    except Exception as e:
        print(f"Failed to download Tableau Workbooks: {e}")