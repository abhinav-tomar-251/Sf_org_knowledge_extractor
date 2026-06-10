import json

def export_global_describe(
    sf,
    output_folder
):

    data = sf.describe()

    path = output_folder / "global_describe.json"

    with open(path, "w") as f:
        json.dump(
            data,
            f,
            indent=2
        )


def export_object_descriptions(
    sf,
    output_folder
):

    object_folder = output_folder / "objects"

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

            with open(
                object_folder /
                f"{name}.json",
                "w"
            ) as f:

                json.dump(
                    desc,
                    f,
                    indent=2
                )

            print(
                f"Downloaded {name}"
            )

        except Exception as e:

            print(
                f"Failed {name}",
                e
            )