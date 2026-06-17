import json
import re
from pathlib import Path
from src.utils.file_utils import save_json
from src.config import FIELD_HISTORY_LIMIT, EXTRACT_FIELD_HISTORY
from src.metadata.tooling_client import tooling_query

def discover_state_fields(object_folder):
    """
    Dynamically scans all extracted SObject schemas to find 'State' or 'Status' fields.
    Returns a dictionary mapping object names to lists of state field data.
    """
    state_fields = {}
    
    # Generic keywords indicating a lifecycle state
    state_keywords = re.compile(r'(status|stage|state|phase|result|outcome)', re.IGNORECASE)
    
    for obj_file in object_folder.glob("*.json"):
        try:
            with open(obj_file, "r", encoding="utf-8") as f:
                obj_data = json.load(f)
                
            obj_name = obj_data.get("name")
            fields = obj_data.get("fields", [])
            
            obj_state_fields = []
            
            for field in fields:
                field_name = field.get("name", "")
                field_label = field.get("label", "")
                field_type = field.get("type", "")
                
                # Identify picklist fields that represent state
                if field_type in ("picklist", "multipicklist"):
                    if state_keywords.search(field_name) or state_keywords.search(field_label):
                        # Extract picklist values
                        values = [v.get("value") for v in field.get("picklistValues", []) if v.get("active")]
                        
                        obj_state_fields.append({
                            "name": field_name,
                            "label": field_label,
                            "type": field_type,
                            "values": values
                        })
                        
            if obj_state_fields:
                state_fields[obj_name] = obj_state_fields
                
        except Exception as e:
            print(f"Error analyzing object schema {obj_file.name}: {e}")
            
    return state_fields

def extract_field_history(sf, obj_name, field_name):
    """
    Attempts to query the Field History table for a given object and state field.
    """
    # Salesforce standard objects usually use "ObjectNameHistory", but sometimes "ObjectFieldHistory"
    # Custom objects usually use "CustomObject__History"
    
    history_obj = None
    if obj_name.endswith("__c"):
        history_obj = obj_name.replace("__c", "__History")
    else:
        # Standard object
        history_obj = f"{obj_name}History"
        
    query = f"""
    SELECT Id, Field, OldValue, NewValue, CreatedDate, CreatedById
    FROM {history_obj}
    WHERE Field = '{field_name}'
    ORDER BY CreatedDate DESC
    LIMIT {FIELD_HISTORY_LIMIT}
    """
    
    try:
        result = sf.query_all(query)
        return result.get("records", [])
    except Exception as e:
        # If the standard history object failed, try the *FieldHistory variant for some standard objects
        if not obj_name.endswith("__c") and not history_obj.endswith("FieldHistory"):
            try:
                history_obj_alt = f"{obj_name}FieldHistory"
                query_alt = query.replace(history_obj, history_obj_alt)
                result = sf.query_all(query_alt)
                return result.get("records", [])
            except Exception:
                pass
        
        # This usually means History tracking is not enabled for the object/field
        return []

def extract_record_types_and_business_processes(sf):
    """
    Extracts Record Type and Business Process metadata to map out lifecycle dependencies.
    """
    try:
        # Query Business Processes
        bp_query = "SELECT Id, Name, Description, TableEnumOrId, IsActive FROM BusinessProcess"
        business_processes = sf.query_all(bp_query).get("records", [])
        
        # Query Record Types
        rt_query = "SELECT Id, Name, DeveloperName, SObjectType, BusinessProcessId, IsActive FROM RecordType"
        record_types = sf.query_all(rt_query).get("records", [])
        
        return {
            "business_processes": business_processes,
            "record_types": record_types
        }
    except Exception as e:
        print(f"Error extracting record types and business processes: {e}")
        return {}

def export_process_flow_metadata(sf, output_folder):
    """
    Main entry point for extracting Universal Process Flow data from the live org.
    This reads local schemas to find state fields, then queries Salesforce for histories.
    """
    process_folder = output_folder / "process_logic"
    process_folder.mkdir(exist_ok=True)
    
    object_folder = output_folder / "objects"
    if not object_folder.exists():
        print("Skipping Universal Process Flow Extraction: 'objects' folder not found. SObjects must be extracted first.")
        return
        
    print("Discovering universal state/status fields across all objects...")
    state_fields = discover_state_fields(object_folder)
    save_json(process_folder / "discovered_state_fields.json", state_fields)
    print(f"Found state fields on {len(state_fields)} objects.")
    
    # Extract Record Type Mappings
    print("Extracting universal Record Type & Business Process mappings...")
    rt_mappings = extract_record_types_and_business_processes(sf)
    save_json(process_folder / "record_type_lifecycles.json", rt_mappings)
    
    # Extract Field History
    if EXTRACT_FIELD_HISTORY:
        print(f"Extracting Field History for discovered state fields (Limit: {FIELD_HISTORY_LIMIT} per field)...")
        all_history = {}
        history_count = 0
        
        for obj_name, fields in state_fields.items():
            obj_history = {}
            for field in fields:
                field_name = field["name"]
                records = extract_field_history(sf, obj_name, field_name)
                if records:
                    obj_history[field_name] = records
                    history_count += len(records)
            
            if obj_history:
                all_history[obj_name] = obj_history
                
        save_json(process_folder / "field_history.json", all_history)
        print(f"Extracted {history_count} total field history records.")
    else:
        print("Skipping Field History extraction (disabled in config).")
