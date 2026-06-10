from src.metadata.tooling_client import tooling_query
from src.utils.file_utils import save_json

def export_ui_metadata(sf, output_folder):
    """
    Extracts the UI components of the Salesforce org, including Lightning FlexiPages,
    Tab Definitions, and full source-code directories for LWCs and Aura Components.
    """
    ui_folder = output_folder / "ui"
    ui_folder.mkdir(exist_ok=True)

    print("Extracting UI components and Lightning source files...")

    # 1. FlexiPages (Lightning Pages layout structures)
    try:
        # Query basic page info without the compound Metadata field
        flexi_query = "SELECT Id, DeveloperName, MasterLabel, Type FROM FlexiPage"
        flexi_pages = tooling_query(sf, flexi_query).get("records", [])
        
        full_flexi_pages = []
        for fp in flexi_pages:
            try:
                fp_id = fp["Id"]
                detail_url = f"{sf.base_url}tooling/sobjects/FlexiPage/{fp_id}"
                response = sf.session.get(
                    detail_url, 
                    headers={"Authorization": f"Bearer {sf.session_id}"}
                )
                response.raise_for_status()
                full_fp = response.json()
                full_flexi_pages.append(full_fp)
            except Exception as e:
                print(f"Failed to download details for FlexiPage {fp.get('DeveloperName')}: {e}")
                
        save_json(ui_folder / "flexi_pages.json", full_flexi_pages)
        print(f"Downloaded {len(full_flexi_pages)} Lightning Pages (FlexiPages)")
    except Exception as e:
        print(f"Failed to download FlexiPages: {e}")

    # 2. Tabs (querying TabDefinition via standard SOQL - Motif removed)
    try:
        tabs_query = "SELECT Id, Name, Label, IsCustom, SobjectName FROM TabDefinition"
        tabs = sf.query_all(tabs_query).get("records", [])
        save_json(ui_folder / "custom_tabs.json", tabs)
        print(f"Downloaded {len(tabs)} Tab Definitions")
    except Exception as e:
        print(f"Failed to download Tab Definitions: {e}")

    # 3. Lightning Web Components (LWC source extraction)
    lwc_folder = ui_folder / "lwc"
    lwc_folder.mkdir(exist_ok=True)
    try:
        bundles_query = "SELECT Id, DeveloperName FROM LightningComponentBundle"
        bundles = tooling_query(sf, bundles_query).get("records", [])
        
        resources_query = "SELECT LightningComponentBundleId, FilePath, Format, Source FROM LightningComponentResource"
        resources = tooling_query(sf, resources_query).get("records", [])
        
        bundle_map = {b["Id"]: b["DeveloperName"] for b in bundles}

        for res in resources:
            bundle_id = res["LightningComponentBundleId"]
            bundle_name = bundle_map.get(bundle_id)
            if not bundle_name:
                continue

            file_path = res["FilePath"]
            source = res["Source"] or ""

            target_file = lwc_folder / bundle_name / file_path.split("lwc/")[-1]
            target_file.parent.mkdir(parents=True, exist_ok=True)
            with open(target_file, "w", encoding="utf-8") as f:
                f.write(source)

        print(f"Downloaded source assets for {len(bundles)} LWC bundles.")
    except Exception as e:
        print(f"Failed to download LWC Bundles: {e}")

    # 4. Aura Components source extraction
    aura_folder = ui_folder / "aura"
    aura_folder.mkdir(exist_ok=True)
    try:
        bundles_query = "SELECT Id, DeveloperName FROM AuraDefinitionBundle"
        bundles = tooling_query(sf, bundles_query).get("records", [])
        
        resources_query = "SELECT AuraDefinitionBundleId, DefType, Format, Source FROM AuraDefinition"
        resources = tooling_query(sf, resources_query).get("records", [])
        
        bundle_map = {b["Id"]: b["DeveloperName"] for b in bundles}
        
        ext_map = {
            "COMPONENT": ".cmp",
            "CONTROLLER": "Controller.js",
            "HELPER": "Helper.js",
            "STYLE": ".css",
            "DOCUMENTATION": ".auradoc",
            "RENDERER": "Renderer.js",
            "DESIGN": ".design",
            "SVG": ".svg"
        }

        for res in resources:
            bundle_id = res["AuraDefinitionBundleId"]
            bundle_name = bundle_map.get(bundle_id)
            if not bundle_name:
                continue

            def_type = res["DefType"]
            source = res["Source"] or ""
            suffix = ext_map.get(def_type, f"_{def_type.lower()}")

            if suffix.endswith(".js"):
                filename = f"{bundle_name}{suffix}"
            else:
                filename = f"{bundle_name}{suffix}"

            target_file = aura_folder / bundle_name / filename
            target_file.parent.mkdir(parents=True, exist_ok=True)
            with open(target_file, "w", encoding="utf-8") as f:
                f.write(source)

        print(f"Downloaded source assets for {len(bundles)} Aura bundles.")
    except Exception as e:
        print(f"Failed to download Aura Bundles: {e}")