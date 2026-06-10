from pathlib import Path

from src.metadata.tooling_client import (
    tooling_query
)

def export_apex_classes(
    sf,
    output_folder
):

    apex_folder = (
        output_folder / "apex"
    )

    apex_folder.mkdir(
        exist_ok=True
    )

    query = """

    SELECT Id,
           Name,
           Body
    FROM ApexClass

    """

    result = tooling_query(
        sf,
        query
    )

    records = result.get(
        "records",
        []
    )

    for record in records:

        try:

            name = record["Name"]

            body = record["Body"]

            path = (
                apex_folder /
                f"{name}.cls"
            )

            with open(
                path,
                "w",
                encoding="utf-8"
            ) as f:

                f.write(body)

            print(
                f"Downloaded Apex: {name}"
            )

        except Exception as e:

            print(
                f"Failed Apex class"
            )

            print(e)