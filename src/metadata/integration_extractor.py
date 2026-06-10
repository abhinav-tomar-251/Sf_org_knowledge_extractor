from src.metadata.tooling_client import tooling_query
from src.utils.file_utils import save_json

def export_integration_metadata(sf, output_folder):
    """
    Extracts external communication configuration structures. Named Credentials are queried
    via standard Tooling/SOQL. Remote Site Settings are documented to be fetched in the Metadata API phase.
    """
    integration_folder = output_folder / "integration"
    integration_folder.mkdir(exist_ok=True)

    print("Extracting Integration configurations...")

    # 1. Named Credentials
    try:
        nc_query = "SELECT Id, DeveloperName, MasterLabel, Endpoint, PrincipalType FROM NamedCredential"
        nc = tooling_query(sf, nc_query).get("records", [])
        save_json(integration_folder / "named_credentials.json", nc)
        print(f"Downloaded {len(nc)} Named Credentials")
    except Exception as e:
        try:
            nc = sf.query_all("SELECT DeveloperName, Endpoint, PrincipalType FROM NamedCredential").get("records", [])
            save_json(integration_folder / "named_credentials.json", nc)
            print(f"Downloaded {len(nc)} Named Credentials (via Standard SOQL)")
        except Exception as e2:
            print(f"Failed to download Named Credentials: {e2}")

    # Note: Remote Site Settings are metadata-only objects and cannot be queried via
    # standard SOQL or Tooling API. They will be retrieved in the next phase using the Metadata API retriever.
    print("Skipping Remote Site Settings (requires Metadata API retriever in Phase 2)")
