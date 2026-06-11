from src.utils.file_utils import save_json
from src.metadata.tooling_client import tooling_query

def export_business_processes(sf, output_folder):
    """
    Extracts lifecycle configurations, SLAs, milestones, stages, and approval definition workflows.
    """
    bp_folder = output_folder / "business_processes"
    bp_folder.mkdir(exist_ok=True)

    print("Extracting Business Processes and Lifecycle stages...")

    # 1. Custom Business Processes (Sales/Support/Lead process headers)
    try:
        bp_query = "SELECT Id, Name, TableEnumOrId, Description FROM BusinessProcess"
        bp = sf.query_all(bp_query).get("records", [])
        save_json(bp_folder / "business_processes.json", bp)
        print(f"Downloaded {len(bp)} Business Processes")
    except Exception as e:
        print(f"Failed to download Business Processes: {e}")

    # 2. Opportunity Stages (Sales Picklist Values)
    try:
        opp_stages = sf.query_all(
            "SELECT Id, MasterLabel, ApiName, IsActive, IsClosed, IsWon, DefaultProbability, ForecastCategoryName FROM OpportunityStage"
        ).get("records", [])
        save_json(bp_folder / "opportunity_stages.json", opp_stages)
        print(f"Downloaded {len(opp_stages)} Opportunity Stages")
    except Exception as e:
        print(f"Failed to download Opportunity Stages: {e}")

    # 3. Case Statuses (Support Picklist Values)
    try:
        case_statuses = sf.query_all(
            "SELECT Id, MasterLabel, ApiName, IsClosed FROM CaseStatus"
        ).get("records", [])
        save_json(bp_folder / "case_statuses.json", case_statuses)
        print(f"Downloaded {len(case_statuses)} Case Statuses")
    except Exception as e:
        print(f"Failed to download Case Statuses: {e}")

    # 4. Lead Statuses (Lead Picklist Values)
    try:
        lead_statuses = sf.query_all(
            "SELECT Id, MasterLabel, ApiName, IsConverted FROM LeadStatus"
        ).get("records", [])
        save_json(bp_folder / "lead_statuses.json", lead_statuses)
        print(f"Downloaded {len(lead_statuses)} Lead Statuses")
    except Exception as e:
        print(f"Failed to download Lead Statuses: {e}")

    # 5. Entitlement SLA Processes
    try:
        sla_query = "SELECT Id, Name, Description, IsActive, BusinessHoursId FROM SlaProcess"
        sla = sf.query_all(sla_query).get("records", [])
        save_json(bp_folder / "sla_processes.json", sla)
        print(f"Downloaded {len(sla)} Entitlement SLA Processes")
    except Exception as e:
        print(f"Failed to download SlaProcess (skipping): {e}")

    # 6. Milestone Types
    try:
        milestones = sf.query_all("SELECT Id, Name, Description, RecurrenceType FROM MilestoneType").get("records", [])
        save_json(bp_folder / "milestone_types.json", milestones)
        print(f"Downloaded {len(milestones)} Milestone Types")
    except Exception as e:
        print(f"Failed to download Milestone Types (skipping): {e}")

    # 7. Approval Chain Definitions
    try:
        approvals = sf.query_all(
            "SELECT Id, DeveloperName, TableEnumOrId, Name, Description, State FROM ProcessDefinition WHERE Type = 'Approval'"
        ).get("records", [])
        save_json(bp_folder / "approval_processes.json", approvals)
        print(f"Downloaded {len(approvals)} Approval Chain Definitions")
    except Exception as e:
        print(f"Failed to download Approval Processes (skipping): {e}")

    # 8. Approval Steps (Process Nodes)
    try:
        steps = sf.query_all(
            "SELECT Id, ProcessDefinitionId, DeveloperName, Name, Description FROM ProcessNode"
        ).get("records", [])
        save_json(bp_folder / "approval_steps.json", steps)
        print(f"Downloaded {len(steps)} Approval Process Steps")
    except Exception as e:
        print(f"Failed to download Approval Steps (skipping): {e}")