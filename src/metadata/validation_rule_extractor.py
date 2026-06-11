from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.metadata.tooling_client import tooling_query
from src.utils.file_utils import save_json

def download_single_validation_rule(sf, record):
    """
    Downloads detailed metadata for a single Validation Rule.
    """
    try:
        record_id = record["Id"]
        
        # Fetch full record details including the compound Metadata and FullName fields
        detail_url = f"{sf.base_url}tooling/sobjects/ValidationRule/{record_id}"
        response = sf.session.get(
            detail_url, 
            headers={"Authorization": f"Bearer {sf.session_id}"}
        )
        response.raise_for_status()
        full_record = response.json()
        
        full_name = full_record.get("FullName")
        if not full_name or "." not in full_name:
            # Fallback to EntityDefinitionId if FullName format is unexpected
            object_name = record.get("EntityDefinitionId") or "Unknown"
            rule_name = record.get("ValidationName") or record_id
        else:
            object_name, rule_name = full_name.split(".", 1)

        metadata = full_record.get("Metadata") or {}

        # Format the output validation rule structure
        rule_data = {
            "Id": record_id,
            "ValidationName": rule_name,
            "Active": metadata.get("active", True),
            "Description": metadata.get("description"),
            "ErrorDisplayField": metadata.get("errorDisplayField"),
            "ErrorMessage": metadata.get("errorMessage"),
            "Formula": metadata.get("errorConditionFormula")
        }
        return object_name, rule_data, True
    except Exception as e:
        rule_name = record.get("ValidationName") or record.get("Id")
        return None, rule_name, e

def export_validation_rules(sf, output_folder, max_workers=15):
    """
    Queries all Validation Rules from the Salesforce Org using the Tooling API.
    Groups the rules by Object API Name and saves them under the 'validation_rules/' directory.
    Uses ThreadPoolExecutor to run details download in parallel.
    """
    # Create the validation_rules output folder
    validation_folder = output_folder / "validation_rules"
    validation_folder.mkdir(exist_ok=True)

    print("Extracting Validation Rules...")

    # Step 1: Query basic ValidationRule information in bulk (using EntityDefinitionId instead of TableEnumOrId)
    query = "SELECT Id, ValidationName, EntityDefinitionId FROM ValidationRule"

    try:
        result = tooling_query(sf, query)
        records = result.get("records", [])

        grouped_rules = defaultdict(list)
        success_count = 0
        fail_count = 0

        # Step 2: Retrieve detailed metadata for each rule individually in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_record = {
                executor.submit(download_single_validation_rule, sf, record): record
                for record in records
            }

            for future in as_completed(future_to_record):
                record = future_to_record[future]
                try:
                    object_name, result_data, success = future.result()
                    if success is True:
                        grouped_rules[object_name].append(result_data)
                        success_count += 1
                        print(f"Downloaded Validation Rule: {object_name}.{result_data['ValidationName']}")
                    else:
                        fail_count += 1
                        print(f"Failed Validation Rule details: {result_data} - Error: {success}")
                except Exception as exc:
                    fail_count += 1
                    print(f"Validation Rule {record.get('ValidationName') or record.get('Id')} generated an exception: {exc}")

        # Step 3: Save grouped rules into separate files named after each Object
        for object_name, rules in grouped_rules.items():
            file_path = validation_folder / f"{object_name}.json"
            save_json(file_path, rules)
            print(f"Saved {len(rules)} Validation Rules for object: {object_name}")

        print(f"Successfully processed Validation Rules: {success_count} succeeded, {fail_count} failed across {len(grouped_rules)} objects.")

    except Exception as e:
        print(f"Failed to query Validation Rules list: {e}")

