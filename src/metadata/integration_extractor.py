from src.metadata.tooling_client import tooling_query
from src.utils.file_utils import save_json

def export_integration_metadata(sf, output_folder):
    """
    Extracts external communication configuration structures.
    Queries Named/External Credentials, External Services, and Remote Site Settings.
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

    # 2. External Credentials
    try:
        ec_query = "SELECT Id, DeveloperName, MasterLabel, AuthenticationProtocol FROM ExternalCredential"
        ec = tooling_query(sf, ec_query).get("records", [])
        save_json(integration_folder / "external_credentials.json", ec)
        print(f"Downloaded {len(ec)} External Credentials")
    except Exception as e:
        print(f"Failed to download External Credentials (skipping): {e}")

    # 3. External Service Registrations
    try:
        es_query = "SELECT Id, DeveloperName, MasterLabel, RegistrationProviderType, SystemModstamp FROM ExternalServiceRegistration"
        es = tooling_query(sf, es_query).get("records", [])
        save_json(integration_folder / "external_services.json", es)
        print(f"Downloaded {len(es)} External Service Registrations")
    except Exception as e:
        print(f"Failed to download External Services (skipping): {e}")

    # 4. Remote Site Settings
    try:
        rss_query = "SELECT Id, SiteName, EndpointUrl, IsActive, Description FROM RemoteSiteSetting"
        rss = tooling_query(sf, rss_query).get("records", [])
        save_json(integration_folder / "remote_site_settings.json", rss)
        print(f"Downloaded {len(rss)} Remote Site Settings")
    except Exception as e:
        print(f"Failed to query RemoteSiteSetting via Tooling API (will rely on Phase 2 XMLs): {e}")