from src.utils.file_utils import save_json

def export_business_processes(sf, output_folder):
    """
    Extracts custom lifecycle and milestone Business Processes (Sales, Support, Lead stages).
    Queries via standard SOQL (not Tooling API).
    """
    bp_folder = output_folder / "business_processes"
    bp_folder.mkdir(exist_ok=True)

    print("Extracting Business Processes...")

    try:
        # DeveloperName is not queryable on BusinessProcess. The unique key is 'Name'.
        bp_query = """
        SELECT Id,
               Name,
               TableEnumOrId,
               Description
        FROM BusinessProcess
        """
        bp = sf.query_all(bp_query).get("records", [])
        save_json(bp_folder / "business_processes.json", bp)
        print(f"Downloaded {len(bp)} Business Processes")
    except Exception as e:
        print(f"Failed to download Business Processes: {e}")