import uuid
import time
import zipfile
import io
from pathlib import Path

def start_metadata_api_retrieval(sf):
    """
    Submits a bulk retrieve request to the Salesforce Metadata SOAP API (asynchronously).
    Returns the job ID and initial state immediately without waiting.
    """
    print("Initiating bulk Metadata API retrieve request (Phase 2)...")

    # Define the package components to retrieve using wildcards
    unpackaged = {
        'Flow': ['*'],
        'Profile': ['*'],
        'PermissionSet': ['*'],
        'Layout': ['*'],
        'RemoteSiteSetting': ['*']
    }

    # Generate a unique client-side UUID process ID for this retrieve request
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
    Polls the status of the Salesforce Metadata retrieve job. Once completed,
    downloads the ZIP package and extracts it into the 'metadata_api/' directory.
    """
    if not job_id:
        print("No Metadata retrieve job ID provided. Skipping download.")
        return

    metadata_folder = output_folder / "metadata_api"
    metadata_folder.mkdir(exist_ok=True)

    print(f"Polling status for Metadata API Job ID: {job_id}...")

    try:
        max_attempts = 120
        attempt = 0
        poll_interval = 5  # seconds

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
            # Download and decode the base64 ZIP payload
            state, error_message, messages, zip_bytes = sf.mdapi.retrieve_zip(job_id)
            
            # Unzip contents directly into output_folder / 'metadata_api'
            print("Extracting ZIP contents...")
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
                z.extractall(path=metadata_folder)
            
            print(f"Metadata ZIP successfully extracted to: {metadata_folder}")
        else:
            print(f"Metadata retrieval failed or timed out. Final status: {state}")
            
    except Exception as e:
        print(f"Failed during Metadata API retrieval polling: {e}")
