from pathlib import Path
from datetime import datetime

def create_snapshot_folder(sf):
    """
    Creates and returns the timestamped snapshot folder path, nested within
    an instance subdomain directory (e.g. metadata_snapshots/subdomain/subdomain-timestamp).
    """
    instance_prefix = sf.sf_instance.split(".")[0]

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    folder = Path(
        f"metadata_snapshots/{instance_prefix}/{instance_prefix}-{timestamp}"
    )

    folder.mkdir(
        parents=True,
        exist_ok=True
    )

    return folder