import argparse
import json
import re
from pathlib import Path


def read_pipeline_data_version(pipeline_file: Path, asset_name: str = "phishing-emails-raw") -> int:
    """Returns the raw data version pinned in ai-pipeline.yaml (azureml:<asset_name>:<version>)."""
    match = re.search(rf"azureml:{re.escape(asset_name)}:(\d+)", pipeline_file.read_text())
    if not match:
        raise ValueError(f"No azureml:{asset_name}:<version> found in {pipeline_file}")
    return int(match.group(1))


def newest_version(assets: list[dict]) -> int | None:
    """Highest numeric version in the output of `az ml data list --name <asset> -o json`."""
    versions = [int(asset["version"]) for asset in assets if str(asset.get("version", "")).isdigit()]
    return max(versions) if versions else None


def needs_training(newest: int | None, model_data_version: str | None) -> bool:
    """Train when there is data and no model yet, or when the data is newer than the model's data."""
    if newest is None:
        return False
    if not model_data_version or not model_data_version.strip().isdigit():
        return True
    return newest > int(model_data_version)


def main():
    """Helper for the CI workflow: read the pinned data version, or decide if the weekly run should train."""

    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)

    pipeline_version = commands.add_parser("pipeline-version", help="Print the raw data version pinned in the pipeline")
    pipeline_version.add_argument("--pipeline", type=str, dest="pipeline", default="ai-pipeline.yaml", help="Path to ai-pipeline.yaml")

    compare = commands.add_parser("compare", help="Print train=true/false and data_version=N for $GITHUB_OUTPUT")
    compare.add_argument("--data_versions_json", type=str, dest="data_versions_json", required=True, help="Output of az ml data list -o json")
    compare.add_argument("--model_data_version", type=str, dest="model_data_version", default="", help="data_version tag of the production model")

    args = parser.parse_args()

    if args.command == "pipeline-version":
        print(read_pipeline_data_version(Path(args.pipeline)))
        return

    assets = json.loads(Path(args.data_versions_json).read_text())
    newest = newest_version(assets)
    print(f"train={str(needs_training(newest, args.model_data_version)).lower()}")
    print(f"data_version={newest if newest is not None else ''}")


if __name__ == "__main__":
    main()
