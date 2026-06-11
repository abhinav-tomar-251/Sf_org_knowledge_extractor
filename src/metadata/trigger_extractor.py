from src.metadata.tooling_client import tooling_query

def export_apex_triggers(sf, output_folder):
    """
    Queries and exports all Apex Trigger definitions from the Salesforce Org.
    Saves triggers under the 'triggers/' directory in the snapshot folder.
    """
    trigger_folder = output_folder / "triggers"
    trigger_folder.mkdir(exist_ok=True)

    print("Extracting Apex Triggers...")

    query = """
    SELECT Id,
           Name,
           TableEnumOrId,
           Body
    FROM ApexTrigger
    """

    try:
        result = tooling_query(sf, query)
        records = result.get("records", [])

        for record in records:
            try:
                name = record["Name"]
                body = record["Body"]
                
                path = trigger_folder / f"{name}.trigger"
                with open(path, "w", encoding="utf-8") as f:
                    f.write(body)
                
                print(f"Downloaded Trigger: {name}")
            except Exception as e:
                print(f"Failed to write trigger file for record {record.get('Name')}: {e}")

        print(f"Successfully processed {len(records)} Triggers.")

    except Exception as e:
        print(f"Failed to query Apex Triggers: {e}")
