import sys
import os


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

# Phase 1 Extractors
from src.metadata.trigger_extractor import export_apex_triggers
from src.metadata.flow_extractor import export_flows
from src.metadata.security_extractor import export_security_model
from src.metadata.ui_extractor import export_ui_metadata
from src.metadata.integration_extractor import export_integration_metadata
from src.metadata.business_process_extractor import export_business_processes
from src.metadata.process_flow_extractor import export_process_flow_metadata
from src.metadata.validation_rule_extractor import export_validation_rules
from src.metadata.automation_run_extractor import export_automation_runs
from src.metadata.marketing_cloud_extractor import export_marketing_cloud
from src.metadata.tableau_extractor import export_tableau_metadata
from src.metadata.mulesoft_extractor import export_mulesoft_metadata

# Phase 2 Metadata API Extractor
from src.metadata.metadata_api_retriever import (
    start_metadata_api_retrieval,
    finish_metadata_api_retrieval
)


def ask_yes_no(prompt, default=False):
    """
    Asks the user a yes/no question via the terminal.
    Falls back to default if the input is empty.
    """
    valid = {"yes": True, "y": True, "ye": True, "no": False, "n": False}
    suffix = " [Y/n]: " if default else " [y/N]: "
    
    while True:
        try:
            choice = input(prompt + suffix).lower().strip()
            if choice == "":
                return default
            elif choice in valid:
                return valid[choice]
            else:
                print("Please respond with 'yes' or 'no' (or 'y' or 'n').")
        except (KeyboardInterrupt, EOFError):
            print()
            return default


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
    snapshot = create_snapshot_folder(sf)

    print(
        f"Snapshot folder created: "
        f"{snapshot}"
    )

    # ---------------------------------
    # START METADATA API RETRIEVER (PHASE 2 - ASYNC REQUEST)
    # ---------------------------------
    # Start compiling the Metadata ZIP on the server in the background
    job_id, job_state = start_metadata_api_retrieval(sf)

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

    export_validation_rules(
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

    # ---------------------------------
    # UNIVERSAL PROCESS FLOW EXTRACTION
    # ---------------------------------
    export_process_flow_metadata(
        sf,
        snapshot
    )

    # ---------------------------------
    # AUTOMATION SCHEDULES & RUNS (Scheduled/Batch Jobs)
    # ---------------------------------
    export_automation_runs(
        sf,
        snapshot
    )

    # ---------------------------------
    # CROSS-CLOUD EXTRACTIONS (Optional & Interactive)
    # ---------------------------------
    is_interactive = sys.stdin.isatty()

    # ---------------------------------
    # MARKETING CLOUD EXTRACTION (Off-platform)
    # ---------------------------------
    run_mc = False
    if os.getenv("MC_CLIENT_ID") and os.getenv("MC_CLIENT_SECRET") and os.getenv("MC_SUBDOMAIN"):
        if is_interactive:
            run_mc = ask_yes_no("Do you want to extract Marketing Cloud metadata?", default=False)
        else:
            run_mc = os.getenv("EXTRACT_MARKETING_CLOUD", "false").lower() in ("true", "1", "yes")
    
    if run_mc:
        export_marketing_cloud(snapshot)
    else:
        print("Skipping Marketing Cloud extraction (disabled or credentials missing).")

    # ---------------------------------
    # TABLEAU EXTRACTION (Off-platform)
    # ---------------------------------
    run_tableau = False
    if os.getenv("TABLEAU_TOKEN_VALUE") and os.getenv("TABLEAU_SERVER_URL") and os.getenv("TABLEAU_SITE_NAME"):
        if is_interactive:
            run_tableau = ask_yes_no("Do you want to extract Tableau metadata?", default=False)
        else:
            run_tableau = os.getenv("EXTRACT_TABLEAU", "false").lower() in ("true", "1", "yes")
            
    if run_tableau:
        export_tableau_metadata(snapshot)
    else:
        print("Skipping Tableau extraction (disabled or credentials missing).")

    # ---------------------------------
    # MULESOFT EXTRACTION (Off-platform)
    # ---------------------------------
    run_mule = False
    if os.getenv("MULESOFT_PASSWORD") and os.getenv("MULESOFT_USERNAME") and os.getenv("MULESOFT_ORG_ID"):
        if is_interactive:
            run_mule = ask_yes_no("Do you want to extract MuleSoft metadata?", default=False)
        else:
            run_mule = os.getenv("EXTRACT_MULESOFT", "false").lower() in ("true", "1", "yes")

    if run_mule:
        export_mulesoft_metadata(snapshot)
    else:
        print("Skipping MuleSoft extraction (disabled or credentials missing).")
    # ---------------------------------
    # FINISH METADATA API RETRIEVER (PHASE 2 - POLL & DOWNLOAD)
    # ---------------------------------
    # Local extractions are finished. Now poll/download the completed zip from the server.
    # We establish a fresh connection client for polling and downloading to avoid socket
    # exhaustion or session throttling caused by parallel Phase 1 extraction threads.
    if job_id:
        print("\nRe-establishing a fresh session for Metadata API download...")
        sf_fresh = connect_salesforce()
        finish_metadata_api_retrieval(sf_fresh, job_id, job_state, snapshot)
    
    print(
        "\n--- Metadata snapshot complete! All 7 Layers Extracted ---"
    )

if __name__ == "__main__":
    main()