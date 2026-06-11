from concurrent.futures import ThreadPoolExecutor, as_completed
from src.metadata.tooling_client import tooling_query
from src.utils.file_utils import save_json

def download_single_flow(sf, record, flow_folder):
    """
    Downloads detailed metadata for a single Flow version.
    """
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
        return name, version, True
    except Exception as e:
        return record.get("MasterLabel") or record.get("Id"), record.get("VersionNumber", 1), e

def export_flows(sf, output_folder, max_workers=15):
    """
    Queries Flow metadata using the Tooling API and exports them as structured JSON files.
    Uses ThreadPoolExecutor to fetch flow details in parallel for efficiency.
    """
    flow_folder = output_folder / "flows"
    flow_folder.mkdir(exist_ok=True)

    print("Extracting Flows and Process Builders...")

    # Query basic flow info without DeveloperName or FullName to prevent bulk query errors
    query = "SELECT Id, MasterLabel, Status, VersionNumber FROM Flow"

    try:
        result = tooling_query(sf, query)
        records = result.get("records", [])

        success_count = 0
        fail_count = 0

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_record = {
                executor.submit(download_single_flow, sf, record, flow_folder): record
                for record in records
            }

            for future in as_completed(future_to_record):
                record = future_to_record[future]
                try:
                    name, version, result = future.result()
                    if result is True:
                        success_count += 1
                        print(f"Downloaded Flow: {name} (v{version})")
                    else:
                        fail_count += 1
                        print(f"Failed Flow: {name} (v{version}) - Error: {result}")
                except Exception as exc:
                    fail_count += 1
                    print(f"Flow {record.get('MasterLabel') or record.get('Id')} generated an exception: {exc}")

        print(f"Successfully processed {success_count} Flows, {fail_count} failed.")

    except Exception as e:
        print(f"Failed to query Flows: {e}")