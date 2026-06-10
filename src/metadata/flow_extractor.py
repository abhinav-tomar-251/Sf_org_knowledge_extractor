from src.metadata.tooling_client import tooling_query
from src.utils.file_utils import save_json

def export_flows(sf, output_folder):
    """
    Queries Flow metadata using the Tooling API and exports them as structured JSON files.
    First retrieves basic flow fields, then calls the Tooling SObject GET endpoint to retrieve the
    complete 'Metadata' compound field and 'FullName' for each version.
    """
    flow_folder = output_folder / "flows"
    flow_folder.mkdir(exist_ok=True)

    print("Extracting Flows and Process Builders...")

    # Query basic flow info without DeveloperName or FullName to prevent bulk query errors
    query = "SELECT Id, MasterLabel, Status, VersionNumber FROM Flow"

    try:
        result = tooling_query(sf, query)
        records = result.get("records", [])

        for record in records:
            try:
                record_id = record["Id"]
                version = record.get("VersionNumber", 1)
                
                # Fetch full record details including the compound Metadata and FullName fields
                detail_url = f"{sf.base_url}tooling/sobjects/Flow/{record_id}"
                response = sf.session.get(
                    detail_url, 
                    headers={"Authorization": f"Bearer {sf.session_id}"}
                )
                response.raise_for_status()
                full_record = response.json()
                
                # Use FullName (the Flow's API name) returned by the detail endpoint
                name = full_record.get("FullName") or full_record.get("MasterLabel") or record_id
                
                file_name = f"{name}_v{version}.json"
                save_json(flow_folder / file_name, full_record)
                print(f"Downloaded Flow: {name} (v{version})")
            except Exception as e:
                print(f"Failed to save Flow {record.get('MasterLabel') or record.get('Id')}: {e}")

        print(f"Successfully processed {len(records)} Flows.")

    except Exception as e:
        print(f"Failed to query Flows: {e}")