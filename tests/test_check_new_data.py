from pathlib import Path

import pytest

from check_new_data import needs_training, newest_version, read_pipeline_data_version

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_reads_the_pinned_version_from_a_pipeline(tmp_path):
    pipeline = tmp_path / "ai-pipeline.yaml"
    pipeline.write_text("jobs:\n  dataprep:\n    inputs:\n      data:\n        path: azureml:phishing-emails-raw:3\n")
    assert read_pipeline_data_version(pipeline) == 3


def test_the_real_pipeline_pins_a_raw_data_version():
    assert read_pipeline_data_version(REPO_ROOT / "ai-pipeline.yaml") >= 1


def test_missing_pin_raises(tmp_path):
    pipeline = tmp_path / "ai-pipeline.yaml"
    pipeline.write_text("jobs: {}\n")
    with pytest.raises(ValueError):
        read_pipeline_data_version(pipeline)


def test_newest_version_is_numeric_not_alphabetical():
    assets = [{"version": "9"}, {"version": "10"}, {"version": "2"}, {"version": "draft"}]
    assert newest_version(assets) == 10


def test_newest_version_of_no_assets_is_none():
    assert newest_version([]) is None


@pytest.mark.parametrize(
    ("newest", "model_data_version", "expected"),
    [
        (3, "2", True),
        (2, "2", False),
        (2, "", True),
        (2, None, True),
        (None, "2", False),
    ],
)
def test_needs_training(newest, model_data_version, expected):
    assert needs_training(newest, model_data_version) is expected
