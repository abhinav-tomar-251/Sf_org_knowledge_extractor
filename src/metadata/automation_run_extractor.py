from src.utils.file_utils import save_json

def export_automation_runs(sf, output_folder):
    """
    Extracts configured scheduled cron jobs and active/historic batch job run status records.
    """
    run_folder = output_folder / "automation_runs"
    run_folder.mkdir(exist_ok=True)

    print("Extracting Scheduled and Batch Job runs...")

    # 1. Scheduled Cron Jobs
    try:
        cron_query = """
        SELECT Id, 
               CronJobDetail.Name, 
               CronJobDetail.JobType, 
               State, 
               StartTime, 
               NextFireTime, 
               PreviousFireTime, 
               CronExpression 
        FROM CronTrigger
        """
        cron_jobs = sf.query_all(cron_query).get("records", [])
        save_json(run_folder / "scheduled_jobs.json", cron_jobs)
        print(f"Downloaded {len(cron_jobs)} Scheduled Cron Jobs")
    except Exception as e:
        print(f"Failed to download Scheduled Jobs: {e}")

    # 2. Batch & Async Apex Job executions (Active or recently completed)
    try:
        batch_query = """
        SELECT Id, 
               JobType, 
               Status, 
               NumberOfErrors, 
               MethodName, 
               ApexClassId, 
               ApexClass.Name,
               CreatedDate,
               CompletedDate
        FROM AsyncApexJob 
        WHERE JobType IN ('BatchApex', 'ScheduledApex', 'Queueable')
        ORDER BY CreatedDate DESC
        LIMIT 1000
        """
        batch_jobs = sf.query_all(batch_query).get("records", [])
        save_json(run_folder / "batch_job_runs.json", batch_jobs)
        print(f"Downloaded {len(batch_jobs)} Batch/Async Apex Job execution records")
    except Exception as e:
        print(f"Failed to download Batch/Async Job executions: {e}")