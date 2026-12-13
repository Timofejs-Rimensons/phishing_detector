import pandas as pd
import pytest

from prepare import prepare_dataframe

COLUMNS = dict(text_column="Email Text", label_column="Email Type", positive_label="Phishing Email", negative_label="Safe Email")


@pytest.fixture
def raw():
    return pd.DataFrame({
        "Unnamed: 0": [0, 1, 2, 3, 4, 5],
        "Email Text": [
            "Click http://a.example now",
            "CLICK   https://b.example now",
            "Hello team",
            None,
            "Meeting at 3",
            "<br>",
        ],
        "Email Type": ["Phishing Email", "Phishing Email", " Safe Email ", "Safe Email", "Spam?", "Safe Email"],
    })


def test_output_has_only_text_and_binary_label(raw):
    data, _ = prepare_dataframe(raw, **COLUMNS)
    assert list(data.columns) == ["text", "label"]
    assert set(data["label"]) <= {0, 1}


def test_rows_are_cleaned_mapped_and_deduplicated(raw):
    data, stats = prepare_dataframe(raw, **COLUMNS)
    assert data.to_dict("records") == [
        {"text": "click urltoken now", "label": 1},
        {"text": "hello team", "label": 0},
    ]
    assert stats.input_rows == 6
    assert stats.unknown_label_rows == 1
    assert stats.empty_text_rows == 2
    assert stats.duplicate_rows == 1
    assert stats.output_rows == 2
    assert stats.phishing_ratio == 0.5


def test_missing_column_names_the_available_columns(raw):
    with pytest.raises(ValueError, match="Available columns"):
        prepare_dataframe(raw, text_column="Body", label_column="Email Type", positive_label="Phishing Email", negative_label="Safe Email")
