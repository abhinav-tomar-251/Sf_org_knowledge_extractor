import re
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

class SalesforceDependencyGraph:
    def __init__(self, snapshot_folder):
        self.snapshot_path = Path(snapshot_folder)
        self.nodes = []
        self.edges = []
        self._node_set = set()

    def add_node(self, node_id, node_type, name, properties=None):
        if node_id not in self._node_set:
            self.nodes.append({
                "id": node_id,
                "type": node_type,
                "name": name,
                "properties": properties or {}
            })
            self._node_set.add(node_id)

    def add_edge(self, source, target, relationship_type):
        self.edges.append({
            "source": source,
            "target": target,
            "type": relationship_type
        })

    # ----------------------------------------------------------------
    # 1. PARSE DATA MODEL (SObjects, Fields, Validation Rules, Layouts)
    # ----------------------------------------------------------------
    def parse_data_model(self):
        print("Parsing SObjects and Fields...")
        objects_dir = self.snapshot_path / "objects"
        if not objects_dir.exists():
            return

        for obj_file in objects_dir.glob("*.json"):
            try:
                with open(obj_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                obj_name = data.get("name")
                is_custom = data.get("custom", False)
                obj_type = "CustomObject" if is_custom else "StandardObject"
                
                self.add_node(obj_name, obj_type, obj_name, {
                    "label": data.get("label"),
                    "keyPrefix": data.get("keyPrefix")
                })

                for field in data.get("fields", []):
                    field_name = field.get("name")
                    field_id = f"{obj_name}.{field_name}"
                    field_type = field.get("type")
                    
                    self.add_node(field_id, "SObjectField", field_name, {
                        "type": field_type,
                        "label": field.get("label")
                    })
                    self.add_edge(obj_name, field_id, "CONTAINS")

                    if field_type == "reference":
                        for target in field.get("referenceTo", []):
                            is_master = field.get("relationshipOrder") is not None
                            rel_type = "MASTER_DETAIL_TO" if is_master else "LOOKUP_TO"
                            self.add_edge(field_id, target, rel_type)

            except Exception as e:
                print(f"Error parsing SObject file {obj_file.name}: {e}")

        # Validation Rules
        print("Parsing Validation Rules...")
        vr_dir = self.snapshot_path / "validation_rules"
        if vr_dir.exists():
            for vr_file in vr_dir.glob("*.json"):
                try:
                    with open(vr_file, "r", encoding="utf-8") as f:
                        rules = json.load(f)
                    for rule in rules:
                        rule_name = rule.get("ValidationName")
                        obj_name = vr_file.stem
                        rule_id = f"ValidationRule.{obj_name}.{rule_name}"
                        
                        self.add_node(rule_id, "ValidationRule", rule_name, {
                            "active": rule.get("Active"),
                            "formula": rule.get("Formula")
                        })
                        self.add_edge(rule_id, obj_name, "VALIDATES_OBJECT")
                        
                        # Find referenced fields in formula
                        formula = rule.get("Formula") or ""
                        for field in self.find_fields_in_text(obj_name, formula):
                            self.add_edge(rule_id, f"{obj_name}.{field}", "VALIDATES_FIELD")
                except Exception as e:
                    print(f"Error parsing validation rules {vr_file.name}: {e}")

        # Page Layouts (XML parsing)
        print("Parsing Page Layouts...")
        layouts_dir = self.snapshot_path / "metadata_api" / "layouts"
        if layouts_dir.exists():
            for layout_file in layouts_dir.glob("*.layout"):
                try:
                    tree = ET.parse(layout_file)
                    root = tree.getroot()
                    ns = {"ns": "http://soap.sforce.com/2006/04/metadata"}
                    
                    layout_name = layout_file.stem
                    obj_name = layout_name.split("-")[0]
                    self.add_node(layout_name, "Layout", layout_name)
                    self.add_edge(layout_name, obj_name, "ASSOCIATED_WITH")

                    for field_el in root.findall(".//ns:layoutItems/ns:field", ns):
                        field_name = field_el.text
                        if field_name:
                            self.add_edge(layout_name, f"{obj_name}.{field_name}", "DISPLAYS_FIELD")
                except Exception as e:
                    print(f"Error parsing layout file {layout_file.name}: {e}")

    # ----------------------------------------------------------------
    # 2. PARSE SECURITY (Profiles Layout Assignments)
    # ----------------------------------------------------------------
    def parse_security(self):
        print("Parsing Profile Layout Assignments...")
        profiles_dir = self.snapshot_path / "metadata_api" / "profiles"
        if profiles_dir.exists():
            for prof_file in profiles_dir.glob("*.profile"):
                try:
                    tree = ET.parse(prof_file)
                    root = tree.getroot()
                    ns = {"ns": "http://soap.sforce.com/2006/04/metadata"}
                    
                    prof_name = prof_file.stem
                    self.add_node(prof_name, "Profile", prof_name)

                    for assign in root.findall(".//ns:layoutAssignments", ns):
                        layout_el = assign.find("ns:layout", ns)
                        if layout_el is not None and layout_el.text:
                            layout_name = layout_el.text
                            self.add_edge(prof_name, layout_name, "ASSIGNED_LAYOUT")
                except Exception as e:
                    print(f"Error parsing profile file {prof_file.name}: {e}")

    # ----------------------------------------------------------------
    # 3. PARSE AUTOMATION (Flows, Process Builders, Workflows, Approvals)
    # ----------------------------------------------------------------
    def parse_automation(self):
        print("Parsing Flows and Process Builders...")
        flows_dir = self.snapshot_path / "flows"
        if flows_dir.exists():
            for flow_file in flows_dir.glob("*.json"):
                try:
                    with open(flow_file, "r", encoding="utf-8") as f:
                        flow_data = json.load(f)

                    metadata = flow_data.get("Metadata") or {}
                    flow_name = flow_data.get("DeveloperName") or flow_file.stem.split("_v")[0]
                    flow_id = f"Flow.{flow_name}"
                    
                    self.add_node(flow_id, "Flow", flow_name, {
                        "type": metadata.get("processType", "Flow"),
                        "status": flow_data.get("Status")
                    })

                    for action_key in ["recordLookups", "recordUpdates", "recordCreates", "recordDeletes"]:
                        for act in metadata.get(action_key, []):
                            obj = act.get("object")
                            if obj:
                                self.add_edge(flow_id, obj, "ACCESSES_OBJECT")
                                for filt in act.get("filters", []):
                                    field = filt.get("field")
                                    if field:
                                        self.add_edge(flow_id, f"{obj}.{field}", "REFERENCES_FIELD")
                                for assign in act.get("inputAssignments", []):
                                    field = assign.get("field")
                                    if field:
                                        self.add_edge(flow_id, f"{obj}.{field}", "UPDATES_FIELD")

                    for sub in metadata.get("subflows", []):
                        if sub.get("flowName"):
                            self.add_edge(flow_id, f"Flow.{sub.get('flowName')}", "CALLS_SUBFLOW")

                    for call in metadata.get("actionCalls", []):
                        if call.get("actionType") == "apex" and call.get("actionName"):
                            self.add_edge(flow_id, f"ApexClass.{call.get('actionName')}", "CALLS_APEX")
                except Exception as e:
                    print(f"Error parsing Flow {flow_file.name}: {e}")

        # Parse Workflow Rules (XML)
        print("Parsing Workflows...")
        wf_dir = self.snapshot_path / "metadata_api" / "workflows"
        if wf_dir.exists():
            for wf_file in wf_dir.glob("*.workflow"):
                try:
                    tree = ET.parse(wf_file)
                    root = tree.getroot()
                    ns = {"ns": "http://soap.sforce.com/2006/04/metadata"}
                    
                    obj_name = wf_file.stem
                    for rule in root.findall(".//ns:rules", ns):
                        rule_name = rule.find("ns:fullName", ns).text
                        rule_id = f"WorkflowRule.{obj_name}.{rule_name}"
                        self.add_node(rule_id, "WorkflowRule", rule_name)
                        self.add_edge(rule_id, obj_name, "TRIGGERS_ON")

                    # Parse Field Updates
                    for update in root.findall(".//ns:fieldUpdates", ns):
                        field = update.find("ns:field", ns).text
                        update_name = update.find("ns:fullName", ns).text
                        self.add_edge(obj_name, f"{obj_name}.{field}", "UPDATES_FIELD")
                except Exception as e:
                    print(f"Error parsing workflow file {wf_file.name}: {e}")

        # Parse Approval Processes (XML)
        print("Parsing Approval Processes...")
        ap_dir = self.snapshot_path / "metadata_api" / "approvalProcesses"
        if ap_dir.exists():
            for ap_file in ap_dir.glob("*.approvalProcess"):
                try:
                    tree = ET.parse(ap_file)
                    root = tree.getroot()
                    ns = {"ns": "http://soap.sforce.com/2006/04/metadata"}
                    
                    ap_name = ap_file.stem
                    obj_name = ap_name.split(".")[0]
                    self.add_node(ap_name, "ApprovalProcess", ap_name)
                    self.add_edge(ap_name, obj_name, "APPROVES_OBJECT")
                except Exception as e:
                    print(f"Error parsing approval file {ap_file.name}: {e}")

    # ----------------------------------------------------------------
    # 4. PARSE CODE LAYER (Apex Classes & Triggers)
    # ----------------------------------------------------------------
    def parse_code_layer(self):
        print("Parsing Apex codebase...")
        
        # Triggers
        triggers_dir = self.snapshot_path / "triggers"
        if triggers_dir.exists():
            for trg_file in triggers_dir.glob("*.trigger"):
                try:
                    with open(trg_file, "r", encoding="utf-8") as f:
                        code = f.read()
                    
                    trg_name = trg_file.stem
                    trg_id = f"ApexTrigger.{trg_name}"
                    
                    match = re.search(r"trigger\s+\w+\s+on\s+(\w+)\s*\(", code, re.IGNORECASE)
                    obj_name = match.group(1) if match else "Unknown"

                    self.add_node(trg_id, "ApexTrigger", trg_name)
                    if obj_name != "Unknown":
                        self.add_edge(trg_id, obj_name, "TRIGGERS_ON")

                    for class_node in self.find_class_references(code):
                        self.add_edge(trg_id, f"ApexClass.{class_node}", "CALLS_CLASS")
                except Exception as e:
                    print(f"Error parsing Trigger {trg_file.name}: {e}")

        # Apex Classes
        apex_dir = self.snapshot_path / "apex"
        if apex_dir.exists():
            for cls_file in apex_dir.glob("*.cls"):
                try:
                    with open(cls_file, "r", encoding="utf-8") as f:
                        code = f.read()
                    
                    cls_name = cls_file.stem
                    cls_id = f"ApexClass.{cls_name}"
                    self.add_node(cls_id, "ApexClass", cls_name)

                    if "Http.send" in code or "HttpRequest" in code:
                        self.add_node("Integration.HttpCallout", "NamedCredential", "Apex Callout Endpoint")
                        self.add_edge(cls_id, "Integration.HttpCallout", "CALLOUTS_TO")

                    # Parse SOQL queries for Objects and Fields
                    matches = re.findall(r"\[\s*SELECT\s+(.*?)\s+FROM\s+(\w+)", code, re.DOTALL | re.IGNORECASE)
                    for select_fields, sobject in matches:
                        if sobject.upper() not in ["LIMIT", "WHERE", "AND", "OR", "ORDER"]:
                            self.add_edge(cls_id, sobject, "QUERIES_OBJECT")
                            
                            # Fields
                            field_list = [f.strip() for f in re.split(r",|\s", select_fields) if f.strip()]
                            for f in field_list:
                                if re.match(r"^[a-zA-Z0-9_]+$", f) and f.upper() not in ["COUNT", "SUM", "MIN", "MAX"]:
                                    self.add_edge(cls_id, f"{sobject}.{f}", "QUERIES_FIELD")

                    for target_class in self.find_class_references(code):
                        if target_class != cls_name:
                            self.add_edge(cls_id, f"ApexClass.{target_class}", "CALLS_CLASS")
                except Exception as e:
                    print(f"Error parsing Class {cls_file.name}: {e}")

    # ----------------------------------------------------------------
    # 5. PARSE UI LAYER (LWC & Aura Imports)
    # ----------------------------------------------------------------
    def parse_ui_layer(self):
        print("Parsing UI Components (LWC and Aura)...")
        ui_dir = self.snapshot_path / "ui"
        if not ui_dir.exists():
            return

        # 1. LWC
        lwc_dir = ui_dir / "lwc"
        if lwc_dir.exists():
            for comp_folder in lwc_dir.iterdir():
                if comp_folder.is_dir():
                    comp_name = comp_folder.name
                    comp_id = f"LwcComponent.{comp_name}"
                    self.add_node(comp_id, "LwcComponent", comp_name)
                    
                    # Scan JavaScript files for Apex controller imports
                    for js_file in comp_folder.glob("*.js"):
                        try:
                            with open(js_file, "r", encoding="utf-8") as f:
                                code = f.read()
                            
                            imports = re.findall(r"@salesforce/apex/(\w+)\.", code)
                            for apex_class in set(imports):
                                self.add_edge(comp_id, f"ApexClass.{apex_class}", "CALLS_APEX")
                        except Exception as e:
                            print(f"Error parsing LWC JS file {js_file.name}: {e}")

        # 2. Aura
        aura_dir = ui_dir / "aura"
        if aura_dir.exists():
            for comp_folder in aura_dir.iterdir():
                if comp_folder.is_dir():
                    comp_name = comp_folder.name
                    comp_id = f"AuraComponent.{comp_name}"
                    self.add_node(comp_id, "AuraComponent", comp_name)
                    
                    # Scan component XML controllers
                    for cmp_file in comp_folder.glob("*.cmp"):
                        try:
                            tree = ET.parse(cmp_file)
                            root = tree.getroot()
                            controller = root.get("controller")
                            if controller:
                                self.add_edge(comp_id, f"ApexClass.{controller}", "CALLS_APEX")
                        except Exception as e:
                            print(f"Error parsing Aura file {cmp_file.name}: {e}")

    # ----------------------------------------------------------------
    # HELPERS
    # ----------------------------------------------------------------
    def find_class_references(self, code_text):
        found = set()
        words = re.findall(r"\b([A-Z]\w+)\b", code_text)
        keywords = {"String", "Integer", "Boolean", "List", "Set", "Map", "Select", "From", "Where", "Database"}
        for word in words:
            if word not in keywords:
                if (self.snapshot_path / "apex" / f"{word}.cls").exists():
                    found.add(word)
        return found

    def find_fields_in_text(self, object_name, text):
        found = set()
        words = re.findall(r"\b(\w+)\b", text)
        describe_file = self.snapshot_path / "objects" / f"{object_name}.json"
        if describe_file.exists():
            try:
                with open(describe_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                field_set = {f["name"] for f in data.get("fields", [])}
                for word in words:
                    if word in field_set:
                        found.add(word)
            except:
                pass
        return found

    # ----------------------------------------------------------------
    # EXPORT
    # ----------------------------------------------------------------
    def save_graph(self):
        output_file = self.snapshot_path / "dependency_graph.json"
        graph = {
            "nodes": self.nodes,
            "edges": self.edges
        }
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(graph, f, indent=2)
        print(f"\nDependency Graph saved successfully to: {output_file}")
        print(f"Total Nodes: {len(self.nodes)}, Total Edges: {len(self.edges)}")


# Helper to dynamically discover and select snapshot folder
def select_snapshot_folder(base_dir="metadata_snapshots"):
    p = Path(base_dir)
    if not p.exists():
        raise Exception(f"Base directory '{base_dir}' does not exist.")
    
    subdirs = [x for x in p.iterdir() if x.is_dir() and x.name != "current_state"]
    if not subdirs:
        if (p / "current_state").exists():
            return p / "current_state"
        raise Exception("No snapshot directories found.")
        
    # Check for nested instance directories vs flat snapshot directories.
    instance_dirs = []
    flat_snapshots = []
    
    for d in subdirs:
        has_subdirs = any(c.is_dir() for c in d.iterdir())
        if has_subdirs:
            instance_dirs.append(d)
        else:
            flat_snapshots.append(d)
            
    is_interactive = sys.stdin.isatty()
    
    if instance_dirs:
        selected_instance_dir = None
        if len(instance_dirs) == 1 and not flat_snapshots:
            selected_instance_dir = instance_dirs[0]
            print(f"Selected Salesforce Instance: {selected_instance_dir.name}")
        elif not is_interactive:
            # Sort by modification time
            all_options = instance_dirs + flat_snapshots
            selected = max(all_options, key=lambda d: d.stat().st_mtime)
            if selected in instance_dirs:
                selected_instance_dir = selected
                print(f"Non-interactive: selected latest instance directory: {selected_instance_dir.name}")
            else:
                print(f"Non-interactive: selected latest flat snapshot: {selected.name}")
                return selected
        else:
            print("\nAvailable Salesforce Instances & Snapshots:")
            options = []
            for d in instance_dirs:
                options.append((d, "instance"))
            for d in flat_snapshots:
                options.append((d, "flat"))
                
            for idx, (d, t) in enumerate(options, 1):
                type_label = "[Instance Folder]" if t == "instance" else "[Legacy Snapshot]"
                print(f"{idx}) {d.name} {type_label}")
                
            while True:
                try:
                    ans = input(f"\nSelect an option [1-{len(options)}] (default: 1): ").strip()
                    if ans == "":
                        selected_choice = options[0]
                        break
                    val = int(ans)
                    if 1 <= val <= len(options):
                        selected_choice = options[val - 1]
                        break
                    else:
                        print(f"Please enter a number between 1 and {len(options)}.")
                except ValueError:
                    print("Invalid input. Please enter a valid number.")
                except (KeyboardInterrupt, EOFError):
                    print("\nSelection cancelled. Using default.")
                    selected_choice = options[0]
                    break
            
            if selected_choice[1] == "flat":
                return selected_choice[0]
            else:
                selected_instance_dir = selected_choice[0]
                
        # Now find snapshot directories under selected instance
        snapshot_dirs = [x for x in selected_instance_dir.iterdir() if x.is_dir()]
        if not snapshot_dirs:
            raise Exception(f"No snapshot folders found under '{selected_instance_dir}'.")
            
        # Sort from latest to oldest (alphabetically descending)
        snapshot_dirs.sort(key=lambda d: d.name, reverse=True)
        
        if not is_interactive:
            selected_snapshot_dir = snapshot_dirs[0]
            print(f"Non-interactive: defaulted to latest snapshot: {selected_snapshot_dir.name}")
            return selected_snapshot_dir
        else:
            print(f"\nAvailable snapshots for {selected_instance_dir.name} (latest to oldest):")
            for idx, d in enumerate(snapshot_dirs, 1):
                suffix = " (Latest)" if idx == 1 else ""
                print(f"{idx}) {d.name}{suffix}")
                
            while True:
                try:
                    ans = input(f"\nSelect a snapshot version [1-{len(snapshot_dirs)}] (default: 1): ").strip()
                    if ans == "":
                        selected_snapshot_dir = snapshot_dirs[0]
                        break
                    val = int(ans)
                    if 1 <= val <= len(snapshot_dirs):
                        selected_snapshot_dir = snapshot_dirs[val - 1]
                        break
                    else:
                        print(f"Please enter a number between 1 and {len(snapshot_dirs)}.")
                except ValueError:
                    print("Invalid input. Please enter a valid number.")
                except (KeyboardInterrupt, EOFError):
                    print("\nSelection cancelled. Using default (latest).")
                    selected_snapshot_dir = snapshot_dirs[0]
                    break
            return selected_snapshot_dir
    else:
        # Only flat snapshots exist
        flat_snapshots.sort(key=lambda d: d.name, reverse=True)
        if not is_interactive:
            print(f"Non-interactive: defaulted to latest legacy snapshot: {flat_snapshots[0].name}")
            return flat_snapshots[0]
        else:
            print("\nAvailable Legacy Snapshots (latest to oldest):")
            for idx, d in enumerate(flat_snapshots, 1):
                suffix = " (Latest)" if idx == 1 else ""
                print(f"{idx}) {d.name}{suffix}")
                
            while True:
                try:
                    ans = input(f"\nSelect a snapshot version [1-{len(flat_snapshots)}] (default: 1): ").strip()
                    if ans == "":
                        return flat_snapshots[0]
                    val = int(ans)
                    if 1 <= val <= len(flat_snapshots):
                        return flat_snapshots[val - 1]
                    else:
                        print(f"Please enter a number between 1 and {len(flat_snapshots)}.")
                except ValueError:
                    print("Invalid input. Please enter a valid number.")
                except (KeyboardInterrupt, EOFError):
                    print("\nSelection cancelled. Using default (latest).")
                    return flat_snapshots[0]


if __name__ == "__main__":
    try:
        selected_snapshot = select_snapshot_folder()
        print(f"\nTarget Snapshot Folder: {selected_snapshot}")
        
        graph = SalesforceDependencyGraph(selected_snapshot)
        graph.parse_data_model()
        graph.parse_security()
        graph.parse_automation()
        graph.parse_code_layer()
        graph.parse_ui_layer()
        graph.save_graph()
    except Exception as e:
        print(f"\nGraph compilation failed: {e}")