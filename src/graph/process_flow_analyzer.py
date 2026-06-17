import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

class ProcessFlowAnalyzer:
    def __init__(self, snapshot_folder):
        self.snapshot_path = Path(snapshot_folder)
        self.process_folder = self.snapshot_path / "process_logic"
        self.process_folder.mkdir(exist_ok=True)
        
        # Load state fields from Layer 1 extractor output, or auto-discover from local schemas
        self.state_fields = self._load_json(self.process_folder / "discovered_state_fields.json", {})
        if not self.state_fields:
            print("  discovered_state_fields.json not found or empty. Auto-discovering from local object schemas...")
            self.state_fields = self._discover_state_fields_locally()
            if self.state_fields:
                self._save_json("discovered_state_fields.json", self.state_fields)
                print(f"  Auto-discovered state fields on {len(self.state_fields)} objects.")
        
        # Output structures
        self.mutations = []
        self.spine = []
        self.nodes = set()
        self.edges = []
        
        # New output structures for Gap implementations
        self.ordered_lifecycles = {}    # Gap 1: stage ordering
        self.stage_gates = []          # Gap 2: validation rule gates
        self.process_chains = []       # Gap 3: multi-hop chains
        self.integration_map = []      # Gap 4: integration ↔ stage
        
        # Build a fast lookup for state fields across the org
        # { "StageName": ["Opportunity", "AnotherObject__c"], "Status": ["Lead", "Case"] }
        self.field_to_objects = defaultdict(list)
        for obj, fields in self.state_fields.items():
            for f in fields:
                self.field_to_objects[f["name"]].append(obj)
    
    def _discover_state_fields_locally(self):
        """
        Fallback: Scans objects/*.json schemas to discover state/status/stage fields
        when discovered_state_fields.json doesn't exist (Layer 1 extractor hasn't run).
        Uses the same logic as process_flow_extractor.discover_state_fields().
        """
        object_folder = self.snapshot_path / "objects"
        if not object_folder.exists():
            return {}
        
        state_keywords = re.compile(r'(status|stage|state|phase|result|outcome)', re.IGNORECASE)
        state_fields = {}
        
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
                    
                    if field_type in ("picklist", "multipicklist"):
                        if state_keywords.search(field_name) or state_keywords.search(field_label):
                            values = [v.get("value") for v in field.get("picklistValues", []) if v.get("active")]
                            obj_state_fields.append({
                                "name": field_name,
                                "label": field_label,
                                "type": field_type,
                                "values": values
                            })
                
                if obj_state_fields:
                    state_fields[obj_name] = obj_state_fields
                    
            except Exception:
                pass
        
        return state_fields

    def _load_json(self, path, default=None):
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return default if default is not None else {}

    def _save_json(self, filename, data):
        with open(self.process_folder / filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def analyze_all(self):
        print("Analyzing Flows...")
        self.analyze_flows()
        
        print("Analyzing Workflow Rules...")
        self.analyze_workflows()
        
        print("Analyzing Apex Code (Highly Comprehensive Regex)...")
        self.analyze_apex()
        
        # --- Gap 1: Chronological Stage Ordering ---
        print("Building Chronological Stage Ordering...")
        self.build_ordered_lifecycles()
        
        # --- Gap 2: Validation Rules as Stage Gates ---
        print("Analyzing Validation Rules as Stage Gates...")
        self.analyze_validation_rules()
        
        # --- Gap 4: Integration ↔ Stage Mapping ---
        print("Mapping Integrations to Stage Transitions...")
        self.map_integrations_to_stages()
        
        print("Generating Unified Graph...")
        self.generate_unified_graph()
        
        # --- Gap 3: Multi-Hop Chain Assembly ---
        print("Assembling Multi-Hop Process Chains...")
        self.assemble_process_chains()
        
        # Save all outputs
        self._save_json("state_mutations.json", self.mutations)
        self._save_json("cross_object_spine.json", self.spine)
        self._save_json("universal_process_graph.json", {"nodes": list(self.nodes), "edges": self.edges})
        self._save_json("ordered_lifecycles.json", self.ordered_lifecycles)
        self._save_json("stage_gates.json", self.stage_gates)
        self._save_json("process_chains.json", self.process_chains)
        self._save_json("integration_stage_map.json", self.integration_map)
        print("Universal Process Flow Analysis Complete.")

    # ─────────────────────────────────────────────────
    # EXISTING: Flow Analysis
    # ─────────────────────────────────────────────────

    def analyze_flows(self):
        flows_dir = self.snapshot_path / "flows"
        if not flows_dir.exists(): return
        
        for flow_file in flows_dir.glob("*.json"):
            flow_data = self._load_json(flow_file)
            metadata = flow_data.get("Metadata", {})
            flow_name = flow_data.get("DeveloperName") or flow_file.stem
            
            # 1. State Mutations (recordUpdates)
            for update in metadata.get("recordUpdates", []):
                obj_target = update.get("object") or "Unknown"
                
                # Handle inputReference like "$Record.Opportunity__r"
                # When object is null, the target object is in inputReference
                if obj_target == "Unknown":
                    input_ref = update.get("inputReference", "")
                    if input_ref:
                        # Extract object name from references like "$Record.Opportunity__r"
                        ref_match = re.search(r'\.(\w+?)(?:__r)?$', input_ref)
                        if ref_match:
                            obj_target = ref_match.group(1)
                
                for assign in update.get("inputAssignments", []):
                    field = assign.get("field")
                    if field in self.field_to_objects:
                        val = assign.get("value", {}).get("stringValue", "Dynamic/Formula")
                        self.mutations.append({
                            "type": "Flow_Update",
                            "source": flow_name,
                            "object": obj_target,
                            "field": field,
                            "mutates_to": val,
                            "trigger_object": metadata.get("start", {}).get("object"),
                            "trigger_type": metadata.get("start", {}).get("recordTriggerType"),
                            "trigger_field": self._get_flow_trigger_field(metadata)
                        })
            
            # 2. Cross-Object Spine (recordCreates)
            for create in metadata.get("recordCreates", []):
                created_obj = create.get("object", "Unknown")
                trigger_obj = metadata.get("start", {}).get("object", "Flow/System")
                
                if created_obj != "Unknown":
                    self.spine.append({
                        "type": "Flow_Create",
                        "source": flow_name,
                        "from_object": trigger_obj,
                        "created_object": created_obj
                    })

    def _get_flow_trigger_field(self, metadata):
        """Extract the field that triggers a flow (from start.filters)."""
        start = metadata.get("start", {})
        filters = start.get("filters", [])
        trigger_fields = []
        for f in filters:
            field = f.get("field")
            if field:
                trigger_fields.append(field)
        return trigger_fields if trigger_fields else None

    # ─────────────────────────────────────────────────
    # EXISTING: Workflow Analysis
    # ─────────────────────────────────────────────────

    def analyze_workflows(self):
        wf_dir = self.snapshot_path / "metadata_api" / "workflows"
        if not wf_dir.exists(): return
        
        ns = {"ns": "http://soap.sforce.com/2006/04/metadata"}
        for wf_file in wf_dir.glob("*.workflow"):
            try:
                tree = ET.parse(wf_file)
                root = tree.getroot()
                obj_name = wf_file.stem
                
                for update in root.findall(".//ns:fieldUpdates", ns):
                    field = update.find("ns:field", ns)
                    if field is not None and field.text in self.field_to_objects:
                        val = update.find("ns:literalValue", ns)
                        val_text = val.text if val is not None else "Dynamic/Formula"
                        name = update.find("ns:fullName", ns)
                        name_text = name.text if name is not None else "UnknownUpdate"
                        
                        self.mutations.append({
                            "type": "Workflow_Update",
                            "source": f"{obj_name}.{name_text}",
                            "object": obj_name,
                            "field": field.text,
                            "mutates_to": val_text,
                            "trigger_object": obj_name,
                            "trigger_type": "Workflow",
                            "trigger_field": None
                        })
            except Exception:
                pass

    # ─────────────────────────────────────────────────
    # EXISTING: Apex Analysis
    # ─────────────────────────────────────────────────

    def analyze_apex(self):
        apex_dirs = [self.snapshot_path / "apex", self.snapshot_path / "triggers"]
        for directory in apex_dirs:
            if not directory.exists(): continue
            
            for file_path in directory.glob("*.*"):
                if file_path.suffix not in [".cls", ".trigger"]: continue
                
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        code = f.read()
                    
                    source_name = file_path.stem
                    is_trigger = file_path.suffix == ".trigger"
                    
                    trigger_obj = "Unknown"
                    if is_trigger:
                        match = re.search(r"trigger\s+\w+\s+on\s+(\w+)\s*\(", code, re.IGNORECASE)
                        if match: trigger_obj = match.group(1)
                    
                    # 1. Direct assignments (obj.StageName = 'Value')
                    for field_name in self.field_to_objects.keys():
                        # match variable.Field = 'Value'
                        pattern = rf"(\w+)\.{field_name}\s*=\s*'([^']+)'"
                        for match in re.finditer(pattern, code, re.IGNORECASE):
                            self.mutations.append({
                                "type": "Apex_Direct_Assign",
                                "source": source_name,
                                "object": trigger_obj if trigger_obj != "Unknown" else "Dynamic",
                                "field": field_name,
                                "mutates_to": match.group(2),
                                "trigger_object": trigger_obj,
                                "trigger_type": "Trigger" if is_trigger else "Apex",
                                "trigger_field": None
                            })
                            
                        # match variable.put('Field', 'Value')
                        pattern2 = rf"(\w+)\.put\s*\(\s*'{field_name}'\s*,\s*'([^']+)'\s*\)"
                        for match in re.finditer(pattern2, code, re.IGNORECASE):
                            self.mutations.append({
                                "type": "Apex_Put_Assign",
                                "source": source_name,
                                "object": trigger_obj if trigger_obj != "Unknown" else "Dynamic",
                                "field": field_name,
                                "mutates_to": match.group(2),
                                "trigger_object": trigger_obj,
                                "trigger_type": "Trigger" if is_trigger else "Apex",
                                "trigger_field": None
                            })

                    # 2. Insertions (Cross-Object Spine)
                    pattern_insert_new = r"insert\s+(?:new\s+)?(\w+__c|\w+)\s*[(\;\[]"
                    for match in re.finditer(pattern_insert_new, code, re.IGNORECASE):
                        created_obj = match.group(1)
                        if created_obj.lower() not in ["list", "set", "map", "database", "string"]:
                            self.spine.append({
                                "type": "Apex_Insert",
                                "source": source_name,
                                "from_object": trigger_obj,
                                "created_object": created_obj
                            })
                            
                    pattern_db_insert = r"Database\.insert\s*\(\s*(?:new\s+)?(\w+__c|\w+)\s*[,\)]"
                    for match in re.finditer(pattern_db_insert, code, re.IGNORECASE):
                        created_obj = match.group(1)
                        if created_obj.lower() not in ["list", "set", "map"]:
                            self.spine.append({
                                "type": "Apex_Database_Insert",
                                "source": source_name,
                                "from_object": trigger_obj,
                                "created_object": created_obj
                            })

                except Exception as e:
                    print(f"Error parsing Apex file {file_path.name}: {e}")

    # ─────────────────────────────────────────────────
    # GAP 1: Chronological Stage Ordering
    # ─────────────────────────────────────────────────

    def build_ordered_lifecycles(self):
        """
        Reads business_processes/*.json files and builds chronologically ordered
        stage lists for each standard lifecycle object (Opportunity, Lead, Case).
        Uses DefaultProbability + IsClosed/IsWon/IsConverted flags for ordering.
        Also builds ordered lifecycles from discovered_state_fields picklist values
        for custom objects.
        """
        bp_dir = self.snapshot_path / "business_processes"
        if not bp_dir.exists():
            return
        
        # Map standard lifecycle files to their object and state field
        lifecycle_files = {
            "opportunity_stages.json": {
                "object": "Opportunity",
                "field": "StageName",
                "sort_key": "DefaultProbability",
                "terminal_flags": ["IsClosed"]
            },
            "lead_statuses.json": {
                "object": "Lead",
                "field": "Status",
                "sort_key": None,  # No probability; use IsConverted as terminal
                "terminal_flags": ["IsConverted"]
            },
            "case_statuses.json": {
                "object": "Case",
                "field": "Status",
                "sort_key": None,
                "terminal_flags": ["IsClosed"]
            }
        }
        
        for filename, config in lifecycle_files.items():
            filepath = bp_dir / filename
            if not filepath.exists():
                continue
            
            stages_raw = self._load_json(filepath, [])
            if not stages_raw:
                continue
            
            # Separate active/open vs terminal stages
            open_stages = []
            terminal_stages = []
            
            for stage in stages_raw:
                label = stage.get("MasterLabel") or stage.get("ApiName", "Unknown")
                prob = stage.get("DefaultProbability")
                is_active = stage.get("IsActive", True)
                
                is_terminal = any(stage.get(flag, False) for flag in config["terminal_flags"])
                is_won = stage.get("IsWon", False)
                
                stage_entry = {
                    "value": label,
                    "probability": prob,
                    "is_active": is_active,
                    "is_terminal": is_terminal,
                    "is_won": is_won
                }
                
                if is_terminal:
                    terminal_stages.append(stage_entry)
                else:
                    open_stages.append(stage_entry)
            
            # Sort open stages by probability (ascending = pipeline progression)
            if config["sort_key"]:
                open_stages.sort(key=lambda s: s["probability"] if s["probability"] is not None else 999)
            
            # Separate terminal into positive (won) and negative (lost) outcomes
            won_stages = [s for s in terminal_stages if s.get("is_won")]
            lost_stages = [s for s in terminal_stages if not s.get("is_won")]
            
            ordered = []
            for i, stage in enumerate(open_stages):
                stage["sort_order"] = i
                ordered.append(stage)
            
            for i, stage in enumerate(won_stages):
                stage["sort_order"] = len(open_stages) + i
                stage["outcome"] = "positive"
                ordered.append(stage)
                
            for i, stage in enumerate(lost_stages):
                stage["sort_order"] = len(open_stages) + len(won_stages) + i
                stage["outcome"] = "negative"
                ordered.append(stage)
            
            # Build TRANSITIONS_TO edges between consecutive non-terminal stages
            for i in range(len(open_stages) - 1):
                self.edges.append({
                    "type": "TRANSITIONS_TO",
                    "source": f"{config['object']}.{open_stages[i]['value']}",
                    "target": f"{config['object']}.{open_stages[i+1]['value']}",
                    "mechanism": "pipeline_progression"
                })
            
            # Last open stage can transition to terminal stages
            if open_stages:
                last_open = open_stages[-1]
                for terminal in terminal_stages:
                    self.edges.append({
                        "type": "TRANSITIONS_TO",
                        "source": f"{config['object']}.{last_open['value']}",
                        "target": f"{config['object']}.{terminal['value']}",
                        "mechanism": "terminal_outcome"
                    })
            
            self.ordered_lifecycles[config["object"]] = {
                "field": config["field"],
                "stages": ordered,
                "active_pipeline": [s["value"] for s in open_stages if s["is_active"]],
                "terminal_positive": [s["value"] for s in won_stages],
                "terminal_negative": [s["value"] for s in lost_stages]
            }
        
        # Also build lifecycles for custom objects from discovered_state_fields
        for obj_name, fields in self.state_fields.items():
            if obj_name in self.ordered_lifecycles:
                continue  # Already handled above
            
            for field in fields:
                values = field.get("values", [])
                if not values:
                    continue
                
                key = f"{obj_name}.{field['name']}"
                if key not in self.ordered_lifecycles:
                    self.ordered_lifecycles[key] = {
                        "field": field["name"],
                        "object": obj_name,
                        "stages": [{"value": v, "sort_order": i} for i, v in enumerate(values)],
                        "note": "Custom object - order based on picklist definition order (may not reflect business sequence)"
                    }
        
        print(f"  Built ordered lifecycles for {len(self.ordered_lifecycles)} objects/fields.")

    # ─────────────────────────────────────────────────
    # GAP 2: Validation Rules as Stage Gates
    # ─────────────────────────────────────────────────

    def analyze_validation_rules(self):
        """
        Parses validation_rules/*.json to find rules that reference state fields.
        When found, registers them as data gates between stages.
        """
        vr_dir = self.snapshot_path / "validation_rules"
        if not vr_dir.exists():
            print("  No validation_rules folder found. Skipping.")
            return
        
        # Collect all state field names for fast matching
        all_state_field_names = set(self.field_to_objects.keys())
        
        gate_count = 0
        for vr_file in vr_dir.glob("*.json"):
            try:
                rules = self._load_json(vr_file, [])
                if not isinstance(rules, list):
                    rules = [rules]
                
                obj_name = vr_file.stem
                
                for rule in rules:
                    if not isinstance(rule, dict):
                        continue
                    
                    formula = rule.get("errorConditionFormula", "") or rule.get("formula", "") or ""
                    is_active = rule.get("active", True)
                    rule_name = rule.get("fullName") or rule.get("name", "Unknown")
                    error_msg = rule.get("errorMessage", "")
                    
                    if not formula or not is_active:
                        continue
                    
                    # Check if formula references any state field
                    referenced_state_fields = []
                    for field_name in all_state_field_names:
                        if field_name in formula:
                            referenced_state_fields.append(field_name)
                    
                    if not referenced_state_fields:
                        continue
                    
                    # Extract stage values referenced in the formula
                    # Patterns: TEXT(StageName) == "Value", ISPICKVAL(StageName, "Value"), StageName = "Value"
                    stage_values = set()
                    
                    # Match ISPICKVAL(FieldName, "Value")
                    for match in re.finditer(r'ISPICKVAL\s*\(\s*\w*\.?(\w+)\s*,\s*["\']([^"\']+)["\']', formula, re.IGNORECASE):
                        if match.group(1) in all_state_field_names:
                            stage_values.add(match.group(2))
                    
                    # Match TEXT(FieldName) == "Value" or FieldName = "Value"
                    for match in re.finditer(r'(?:TEXT\s*\(\s*\w*\.?(\w+)\s*\)\s*[=!]=?\s*["\']([^"\']+)["\'])', formula, re.IGNORECASE):
                        if match.group(1) in all_state_field_names:
                            stage_values.add(match.group(2))
                    
                    # Match direct comparisons: FieldName == "Value"
                    for field_name in referenced_state_fields:
                        for match in re.finditer(rf'{field_name}\s*[=!]=?\s*["\']([^"\']+)["\']', formula, re.IGNORECASE):
                            stage_values.add(match.group(1))
                    
                    # Extract other fields referenced in the formula (these are "required data")
                    # Look for field references like ISBLANK(FieldName), FieldName != null, etc.
                    required_fields = set()
                    
                    # ISBLANK(FieldName) or ISNULL(FieldName)
                    for match in re.finditer(r'IS(?:BLANK|NULL)\s*\(\s*(\w+)', formula, re.IGNORECASE):
                        field_ref = match.group(1)
                        if field_ref not in all_state_field_names and field_ref.lower() not in ["true", "false", "null"]:
                            required_fields.add(field_ref)
                    
                    # LEN(FieldName) patterns
                    for match in re.finditer(r'LEN\s*\(\s*(\w+)', formula, re.IGNORECASE):
                        field_ref = match.group(1)
                        if field_ref not in all_state_field_names:
                            required_fields.add(field_ref)
                    
                    gate_entry = {
                        "object": obj_name,
                        "rule_name": rule_name,
                        "state_fields_referenced": referenced_state_fields,
                        "stage_values_in_formula": list(stage_values),
                        "required_data_fields": list(required_fields),
                        "error_message": error_msg,
                        "formula_snippet": formula[:500]
                    }
                    
                    self.stage_gates.append(gate_entry)
                    gate_count += 1
                    
                    # Add edges to the graph
                    for stage_val in stage_values:
                        node_id = f"{obj_name}.{stage_val}"
                        self.nodes.add(node_id)
                        
                        for req_field in required_fields:
                            self.edges.append({
                                "type": "REQUIRES_DATA",
                                "source": node_id,
                                "target": f"{obj_name}.{req_field}",
                                "rule_name": rule_name,
                                "error_message": error_msg
                            })
                        
                        # The validation rule itself is a gate
                        self.edges.append({
                            "type": "GATES_ENTRY",
                            "target": node_id,
                            "gate": f"ValidationRule:{obj_name}.{rule_name}",
                            "required_fields": list(required_fields)
                        })
                    
            except Exception as e:
                print(f"  Error parsing validation rules {vr_file.name}: {e}")
        
        print(f"  Found {gate_count} validation rules acting as stage gates.")

    # ─────────────────────────────────────────────────
    # GAP 3: Multi-Hop Chain Assembly
    # ─────────────────────────────────────────────────

    def assemble_process_chains(self):
        """
        Walks mutations + cross-object spine to stitch multi-hop chains.
        For each lifecycle object, traces from the first stage through all
        transitions, including cross-object hops.
        """
        # Build lookup indexes
        # mutations_by_target[obj][field][target_value] = [list of mutations]
        mutations_by_target = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        for mut in self.mutations:
            obj = mut["object"]
            field = mut["field"]
            val = mut["mutates_to"]
            if obj not in ("Unknown", "Dynamic") and val != "Dynamic/Formula":
                mutations_by_target[obj][field][val].append(mut)
        
        # spine_by_creator[from_object] = [list of created objects]
        spine_by_source = defaultdict(list)
        for sp in self.spine:
            if sp["from_object"] != "Unknown":
                spine_by_source[sp["from_object"]].append(sp)
        
        # For each ordered lifecycle, walk the stages
        for lifecycle_key, lifecycle_data in self.ordered_lifecycles.items():
            if isinstance(lifecycle_data.get("stages"), list) and len(lifecycle_data["stages"]) < 2:
                continue
            
            obj_name = lifecycle_data.get("object", lifecycle_key.split(".")[0] if "." in lifecycle_key else lifecycle_key)
            field_name = lifecycle_data.get("field", "")
            stages = lifecycle_data.get("stages", [])
            
            chain = {
                "object": obj_name,
                "field": field_name,
                "lifecycle_key": lifecycle_key,
                "steps": []
            }
            
            for i, stage in enumerate(stages):
                stage_val = stage.get("value", "")
                
                step = {
                    "sort_order": i,
                    "stage": stage_val,
                    "is_terminal": stage.get("is_terminal", False),
                    "outcome": stage.get("outcome"),
                    "entered_by": [],
                    "automations_on_entry": [],
                    "cross_object_triggers": [],
                    "gates": [],
                    "exits_to": []
                }
                
                # What mutations TARGET this stage value?
                entering_mutations = mutations_by_target.get(obj_name, {}).get(field_name, {}).get(stage_val, [])
                for mut in entering_mutations:
                    step["entered_by"].append({
                        "automation": mut["source"],
                        "type": mut["type"],
                        "trigger_object": mut.get("trigger_object"),
                        "trigger_type": mut.get("trigger_type"),
                        "trigger_field": mut.get("trigger_field")
                    })
                    
                    # If this mutation is triggered by a different object, it's a cross-object hop
                    trig_obj = mut.get("trigger_object")
                    if trig_obj and trig_obj != obj_name and trig_obj not in ("Unknown", "Flow/System", None):
                        step["cross_object_triggers"].append({
                            "from_object": trig_obj,
                            "via_automation": mut["source"],
                            "trigger_field": mut.get("trigger_field")
                        })
                
                # What spine records show objects being created when this object is at this stage?
                for sp in spine_by_source.get(obj_name, []):
                    step["automations_on_entry"].append({
                        "action": "creates_record",
                        "target_object": sp["created_object"],
                        "via": sp["source"],
                        "type": sp["type"]
                    })
                
                # What validation gates apply to this stage?
                for gate in self.stage_gates:
                    if gate["object"] == obj_name and stage_val in gate.get("stage_values_in_formula", []):
                        step["gates"].append({
                            "rule": gate["rule_name"],
                            "required_fields": gate["required_data_fields"],
                            "error_message": gate["error_message"]
                        })
                
                # What stages can we exit to from here?
                # Check mutations that are sourced from automations triggered on this object
                if not stage.get("is_terminal", False):
                    next_stages = set()
                    for field_vals in mutations_by_target.get(obj_name, {}).get(field_name, {}).items():
                        target_val, muts = field_vals
                        if target_val != stage_val:
                            # Check if any of these mutations could be triggered from this stage
                            next_stages.add(target_val)
                    
                    step["exits_to"] = list(next_stages)
                
                chain["steps"].append(step)
            
            if chain["steps"]:
                self.process_chains.append(chain)
        
        print(f"  Assembled {len(self.process_chains)} process chains.")

    # ─────────────────────────────────────────────────
    # GAP 4: Integration ↔ Stage Mapping
    # ─────────────────────────────────────────────────

    def map_integrations_to_stages(self):
        """
        Cross-references Apex classes that mutate state fields with those that
        make HTTP callouts (detected from code patterns and the dependency graph).
        """
        # Find all Apex sources that mutate state fields
        apex_mutators = set()
        for mut in self.mutations:
            if mut["type"].startswith("Apex_"):
                apex_mutators.add(mut["source"])
        
        if not apex_mutators:
            print("  No Apex-based state mutations found. Skipping integration mapping.")
            return
        
        # Load the dependency graph to find callout edges
        dep_graph_path = self.snapshot_path / "dependency_graph.json"
        dep_graph = self._load_json(dep_graph_path, {})
        
        # Build a set of classes that make HTTP callouts from the dependency graph
        callout_classes = set()
        for edge in dep_graph.get("edges", []):
            if edge.get("type") in ("CALLOUT", "HTTP_CALLOUT", "NAMED_CREDENTIAL_REF"):
                source = edge.get("source", "")
                callout_classes.add(source.split(".")[-1] if "." in source else source)
        
        # Also scan Apex code directly for callout patterns
        apex_dirs = [self.snapshot_path / "apex", self.snapshot_path / "triggers"]
        callout_patterns = [
            r'Http\s+\w+\s*=\s*new\s+Http\s*\(',
            r'HttpRequest\s+\w+\s*=\s*new\s+HttpRequest\s*\(',
            r'\.setEndpoint\s*\(',
            r'\.send\s*\(\s*\w+\s*\)',
            r'EncodingUtil\.urlEncode',
            r'NamedCredential',
            r'callout:',
        ]
        
        for directory in apex_dirs:
            if not directory.exists(): continue
            for file_path in directory.glob("*.*"):
                if file_path.suffix not in [".cls", ".trigger"]: continue
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        code = f.read()
                    for pattern in callout_patterns:
                        if re.search(pattern, code, re.IGNORECASE):
                            callout_classes.add(file_path.stem)
                            break
                except Exception:
                    pass
        
        # Cross-reference: classes that both mutate state AND make callouts
        integration_mutators = apex_mutators & callout_classes
        
        if not integration_mutators:
            # Also check if any callout class is called by a mutator class
            # Load class-to-class call graph from dependency graph
            class_calls = defaultdict(set)
            for edge in dep_graph.get("edges", []):
                if edge.get("type") in ("CALLS_CLASS", "INVOCATION"):
                    src = edge.get("source", "").split(".")[-1] if "." in edge.get("source", "") else edge.get("source", "")
                    tgt = edge.get("target", "").split(".")[-1] if "." in edge.get("target", "") else edge.get("target", "")
                    class_calls[src].add(tgt)
            
            # Check if any mutator calls a callout class
            for mutator in apex_mutators:
                called_by_mutator = class_calls.get(mutator, set())
                downstream_callouts = called_by_mutator & callout_classes
                if downstream_callouts:
                    integration_mutators.add(mutator)
                    for callout_cls in downstream_callouts:
                        integration_mutators.add(callout_cls)
        
        # Map integrations to the specific stage transitions they affect
        for mut in self.mutations:
            if mut["type"].startswith("Apex_") and mut["source"] in integration_mutators:
                self.integration_map.append({
                    "object": mut["object"],
                    "field": mut["field"],
                    "target_stage": mut["mutates_to"],
                    "apex_class": mut["source"],
                    "integration_type": "HTTP_Callout",
                    "automation_type": mut["type"]
                })
                
                # Add edge to graph
                node_id = f"{mut['object']}.{mut['mutates_to']}"
                self.edges.append({
                    "type": "INTEGRATES_WITH",
                    "source": node_id,
                    "target": f"Integration:{mut['source']}",
                    "apex_class": mut["source"]
                })
        
        # Also map named credentials to stages via remote site settings
        integration_dir = self.snapshot_path / "integration"
        if integration_dir.exists():
            remote_sites = self._load_json(integration_dir / "remote_site_settings.json", [])
            named_creds = self._load_json(integration_dir / "named_credentials.json", [])
            
            all_endpoints = []
            for site in (remote_sites if isinstance(remote_sites, list) else []):
                if isinstance(site, dict):
                    all_endpoints.append({
                        "name": site.get("fullName") or site.get("DeveloperName", "Unknown"),
                        "url": site.get("url", ""),
                        "type": "RemoteSiteSetting"
                    })
            for cred in (named_creds if isinstance(named_creds, list) else []):
                if isinstance(cred, dict):
                    all_endpoints.append({
                        "name": cred.get("DeveloperName") or cred.get("fullName", "Unknown"),
                        "url": cred.get("endpoint", ""),
                        "type": "NamedCredential"
                    })
            
            if all_endpoints and self.integration_map:
                for entry in self.integration_map:
                    entry["available_endpoints"] = all_endpoints
        
        print(f"  Mapped {len(self.integration_map)} integration-to-stage links.")

    # ─────────────────────────────────────────────────
    # UNIFIED GRAPH GENERATION (Enhanced)
    # ─────────────────────────────────────────────────

    def generate_unified_graph(self):
        # Nodes: Object.StateValue
        for obj, fields in self.state_fields.items():
            for field in fields:
                for val in field.get("values", []):
                    self.nodes.add(f"{obj}.{val}")
                    
        # Edges from mutations
        for mut in self.mutations:
            obj = mut["object"]
            if obj == "Unknown" or obj == "Dynamic": continue
            val = mut["mutates_to"]
            if val == "Dynamic/Formula": continue
            
            node_id = f"{obj}.{val}"
            self.nodes.add(node_id)
            
            edge_entry = {
                "type": "MUTATION",
                "target": node_id,
                "source_automation": mut["source"],
                "automation_type": mut["type"]
            }
            
            # Include trigger context if available
            if mut.get("trigger_object"):
                edge_entry["trigger_object"] = mut["trigger_object"]
            if mut.get("trigger_field"):
                edge_entry["trigger_field"] = mut["trigger_field"]
            
            self.edges.append(edge_entry)
            
        # Edges from spine
        for sp in self.spine:
            if sp["from_object"] == "Unknown": continue
            self.edges.append({
                "type": "CREATES",
                "source": sp["from_object"],
                "target": sp["created_object"],
                "source_automation": sp["source"],
                "automation_type": sp["type"]
            })

if __name__ == "__main__":
    import sys
    from src.graph.dependency_analyzer import select_snapshot_folder
    try:
        snapshot = select_snapshot_folder()
        analyzer = ProcessFlowAnalyzer(snapshot)
        analyzer.analyze_all()
    except Exception as e:
        print(f"Process Flow Analysis failed: {e}")
