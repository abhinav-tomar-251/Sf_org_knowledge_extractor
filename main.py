from src.auth.salesforce_client import (
    connect_salesforce
)

from src.snapshot.snapshot_manager import (
    create_snapshot_folder
)

# Existing Extractors
from src.metadata.object_extractor import (
    export_global_describe,
    export_object_descriptions
)
from src.metadata.apex_extractor import (
    export_apex_classes
)

# New Extractors
from src.metadata.trigger_extractor import export_apex_triggers
from src.metadata.flow_extractor import export_flows
from src.metadata.security_extractor import export_security_model
from src.metadata.ui_extractor import export_ui_metadata
from src.metadata.integration_extractor import export_integration_metadata
from src.metadata.business_process_extractor import export_business_processes

def main():

    # ---------------------------------
    # CONNECT
    # ---------------------------------
    sf = connect_salesforce()

    print(
        f"Connected to: "
        f"{sf.sf_instance}"
    )

    # ---------------------------------
    # SNAPSHOT
    # ---------------------------------
    snapshot = create_snapshot_folder()

    print(
        f"Snapshot folder created: "
        f"{snapshot}"
    )

    # ---------------------------------
    # OBJECT METADATA (Data Model)
    # ---------------------------------
    export_global_describe(
        sf,
        snapshot
    )

    export_object_descriptions(
        sf,
        snapshot
    )

    # ---------------------------------
    # APEX CLASSES (Code Layer)
    # ---------------------------------
    export_apex_classes(
        sf,
        snapshot
    )

    # ---------------------------------
    # APEX TRIGGERS (Code Layer)
    # ---------------------------------
    export_apex_triggers(
        sf,
        snapshot
    )

    # ---------------------------------
    # FLOWS & AUTOMATIONS (Automation Layer)
    # ---------------------------------
    export_flows(
        sf,
        snapshot
    )

    # ---------------------------------
    # SECURITY MODEL (Profiles/Permissions)
    # ---------------------------------
    export_security_model(
        sf,
        snapshot
    )

    # ---------------------------------
    # UI LAYER (LWC, Aura, FlexiPages, Custom Tabs)
    # ---------------------------------
    export_ui_metadata(
        sf,
        snapshot
    )

    # ---------------------------------
    # INTEGRATION LAYER (Named Credentials, Remote Sites)
    # ---------------------------------
    export_integration_metadata(
        sf,
        snapshot
    )

    # ---------------------------------
    # BUSINESS PROCESSES
    # ---------------------------------
    export_business_processes(
        sf,
        snapshot
    )

    print(
        "\n--- Metadata snapshot complete! All 7 Layers Extracted ---"
    )

if __name__ == "__main__":
    main()