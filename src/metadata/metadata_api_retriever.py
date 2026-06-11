import uuid
import time
import zipfile
import io
from pathlib import Path

def build_full_unpackage(sf):
    """
    Build a package containing every retrievable metadata type dynamically.
    """
    print("Dynamically describing Salesforce metadata types...")
    unpackaged = {}
    try:
        describe = sf.mdapi.describe_metadata()
        
        # Access metadataObjects attribute from SOAP object safely
        metadata_objects = []
        if hasattr(describe, "metadataObjects"):
            metadata_objects = describe.metadataObjects
        elif isinstance(describe, dict):
            metadata_objects = describe.get("metadataObjects", [])

        # Exclude managed packages and standard systems to prevent extraction bloat
        excluded = {"InstalledPackage", "StandardEntity"}

        for obj in metadata_objects:
            xml_name = getattr(obj, "xmlName", None) if not isinstance(obj, dict) else obj.get("xmlName")
            if not xml_name or xml_name in excluded:
                continue

            # In Salesforce Metadata SOAP WSDL, all items returned by describeMetadata
            # are retrievable by definition. No 'retrieveable' attribute exists.
            unpackaged[xml_name] = ["*"]

        print(f"Successfully discovered {len(unpackaged)} retrievable metadata types.")
        
    except Exception as e:
        print(f"Metadata discovery failed: {e}")
        
    # Safety fallback if discovery returned 0 types or encountered an exception
    if not unpackaged:
        print("Falling back to standard targeted metadata types list...")
        unpackaged = {
            # Apex
            'ApexClass': ['*'],
            'ApexComponent': ['*'],
            'ApexPage': ['*'],
            'ApexTrigger': ['*'],

            # Applications / UI
            'Application': ['*'],
            'CustomApplication': ['*'],
            'CustomTab': ['*'],
            'FlexiPage': ['*'],
            'Layout': ['*'],

            # Automation
            'Flow': ['*'],
            'FlowDefinition': ['*'],
            'Workflow': ['*'],
            'ApprovalProcess': ['*'],
            'AssignmentRules': ['*'],
            'AutoResponseRules': ['*'],
            'EscalationRules': ['*'],

            # Objects
            'CustomObject': ['*'],
            'CustomMetadata': ['*'],
            'GlobalValueSet': ['*'],
            'StandardValueSet': ['*'],

            # Security
            'Profile': ['*'],
            'PermissionSet': ['*'],
            'PermissionSetGroup': ['*'],
            'Role': ['*'],
            'SharingRules': ['*'],
            'SharingSettings': ['*'],
            'CustomPermission': ['*'],
            'PermissionSetLicense': ['*'],

            # Integrations
            'ConnectedApp': ['*'],
            'RemoteSiteSetting': ['*'],
            'NamedCredential': ['*'],
            'ExternalCredential': ['*'],
            'ExternalServiceRegistration': ['*'],
            'AuthProvider': ['*'],

            # Experience / Communities (Experience Cloud)
            'Network': ['*'],
            'ExperienceBundle': ['*'],
            'CustomSite': ['*'],
            'SiteDotCom': ['*'],

            # Entitlement Management
            'SlaProcess': ['*'],
            'MilestoneType': ['*'],

            # Reports & Dashboards
            'Report': ['*'],
            'Dashboard': ['*'],

            # Email
            'EmailTemplate': ['*'],
            'Letterhead': ['*'],

            # Static Assets
            'StaticResource': ['*'],
            'Document': ['*'],

            # Territory Management
            'Territory2Model': ['*'],
            'Territory2': ['*'],
            'Territory2Rule': ['*'],
            'Territory2RuleItem': ['*'],
            'Territory2AssignmentRule': ['*'],
            'Territory2AssignmentRuleItem': ['*'],

            # Misc
            'Queue': ['*'],
            'Group': ['*'],
            'Skill': ['*'],
            'ProfileSkill': ['*'],

            # Data Cloud ( CDP ) Components
            'DataCloudConnector': ['*'],
            'DataCloudDataModelRelation': ['*'],
            'CalculatedInsight': ['*'],
            'IdentityResolutionProcess': ['*']
        }
        
    return unpackaged

def start_metadata_api_retrieval(sf):
    """
    Submits a bulk retrieve request dynamically.
    """
    print("Initiating bulk Metadata API retrieve request (Phase 2)...")
    
    # Generate package dynamically
    unpackaged = build_full_unpackage(sf)
    async_process_id = str(uuid.uuid4())

    try:
        job_id, state = sf.mdapi.retrieve(async_process_id, unpackaged=unpackaged)
        print(f"Metadata retrieve job submitted successfully. Job ID: {job_id}, State: {state}")
        return job_id, state
    except Exception as e:
        print(f"Failed to submit Metadata API retrieve request: {e}")
        return None, None

def finish_metadata_api_retrieval(sf, job_id, state, output_folder):
    """
    Polls the status of the retrieve job (up to 3 hours timeout).
    """
    if not job_id:
        print("No Metadata retrieve job ID provided. Skipping download.")
        return

    metadata_folder = output_folder / "metadata_api"
    metadata_folder.mkdir(exist_ok=True)
    print(f"Polling status for Metadata API Job ID: {job_id}...")

    try:
        max_attempts = 1080
        attempt = 0
        poll_interval = 10  # seconds

        while state in ('Queued', 'InProgress') and attempt < max_attempts:
            time.sleep(poll_interval)
            attempt += 1
            state, error_message, messages = sf.mdapi.check_retrieve_status(job_id)
            print(f"Retrieval status (Attempt {attempt}/{max_attempts}): {state}")
            
            if error_message:
                print(f"Salesforce error: {error_message}")
            if messages:
                print(f"Retrieval warnings/messages: {messages}")

        if state == 'Succeeded':
            print("Retrieval completed successfully. Downloading ZIP payload...")
            state, error_message, messages, zip_bytes = sf.mdapi.retrieve_zip(job_id)
            print("Extracting ZIP contents...")
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
                z.extractall(path=metadata_folder)
            print(f"Metadata ZIP successfully extracted to: {metadata_folder}")
        else:
            print(f"Metadata retrieval failed or timed out. Final status: {state}")
    except Exception as e:
        print(f"Failed during Metadata API retrieval polling: {e}")