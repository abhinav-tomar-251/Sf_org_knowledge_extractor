from concurrent.futures import ThreadPoolExecutor, as_completed
from src.utils.file_utils import save_json

def download_single_object(sf, name, object_folder):
    """
    Downloads describe metadata for a single SObject.
    """
    try:
        desc = getattr(sf, name).describe()
        save_json(object_folder / f"{name}.json", desc)
        return name, True
    except Exception as e:
        return name, e

def export_global_describe(sf, output_folder):
    """
    Retrieves the global describe list of all objects.
    """
    data = sf.describe()
    save_json(output_folder / "global_describe.json", data)
    return data

def export_object_descriptions(sf, output_folder, max_workers=15):
    """
    Retrieves individual SObject schema definitions in parallel.
    Uses ThreadPoolExecutor to prevent long wait times on large orgs.
    """
    object_folder = output_folder / "objects"
    object_folder.mkdir(exist_ok=True)

    # Fetch global describe to get list of SObject names
    global_desc = sf.describe()
    objects = global_desc["sobjects"]
    object_names = [obj["name"] for obj in objects]

    print(f"Beginning parallel download of {len(object_names)} SObject descriptions (Workers: {max_workers})...")

    success_count = 0
    fail_count = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all download tasks to thread pool
        future_to_name = {
            executor.submit(download_single_object, sf, name, object_folder): name
            for name in object_names
        }

        # Track progress as threads finish execution
        for future in as_completed(future_to_name):
            name = future_to_name[future]
            try:
                name, result = future.result()
                if result is True:
                    success_count += 1
                else:
                    fail_count += 1
                    print(f"Failed object: {name} - Error: {result}")
            except Exception as exc:
                fail_count += 1
                print(f"Object {name} generated an exception: {exc}")

    print(f"Parallel SObject download complete: {success_count} succeeded, {fail_count} failed.")