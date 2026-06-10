from src.auth import connect_salesforce

sf = connect_salesforce()

print(sf.sf_instance)


# from src.auth import connect_salesforce
# from src.snapshot_manager import create_snapshot_folder
# from src.metadata_fetcher import *

# sf = connect_salesforce()

# snapshot = create_snapshot_folder()

# export_global_describe(
#     sf,
#     snapshot
# )

# export_object_descriptions(
#     sf,
#     snapshot
# )

# print(
#     "Snapshot Complete"
# )