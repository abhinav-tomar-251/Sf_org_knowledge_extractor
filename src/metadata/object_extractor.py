from src.utils.file_utils import save_json

def export_global_describe(
    sf,
    output_folder
):

    data = sf.describe()

    save_json(
        output_folder /
        "global_describe.json",
        data
    )

def export_object_descriptions(
    sf,
    output_folder
):

    object_folder = (
        output_folder / "objects"
    )

    object_folder.mkdir(
        exist_ok=True
    )

    objects = sf.describe()["sobjects"]

    for obj in objects:

        try:

            name = obj["name"]

            desc = getattr(
                sf,
                name
            ).describe()

            save_json(
                object_folder /
                f"{name}.json",
                desc
            )

            print(
                f"Downloaded object: {name}"
            )

        except Exception as e:

            print(
                f"Failed object: {name}"
            )

            print(e)