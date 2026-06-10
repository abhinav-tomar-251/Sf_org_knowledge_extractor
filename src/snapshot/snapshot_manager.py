from pathlib import Path
from datetime import datetime

def create_snapshot_folder():

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    folder = Path(
        f"metadata_snapshots/{timestamp}"
    )

    folder.mkdir(
        parents=True,
        exist_ok=True
    )

    return folder