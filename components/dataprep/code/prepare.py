from dataclasses import dataclass

import pandas as pd

from cleaning import clean_text


@dataclass
class PrepareStats:
    input_rows: int
    unknown_label_rows: int
    empty_text_rows: int
    duplicate_rows: int
    output_rows: int
    phishing_ratio: float


def prepare_dataframe(df: pd.DataFrame, text_column: str, label_column: str, positive_label: str, negative_label: str):
    """Returns a DataFrame with only `text` (cleaned) and `label` (1 = phishing, 0 = safe), plus statistics."""
    missing = [column for column in (text_column, label_column) if column not in df.columns]
    if missing:
        raise ValueError(f"Columns {missing} not found. Available columns: {list(df.columns)}")

    labels = df[label_column].astype("string").str.strip()
    target = labels.map({positive_label: 1, negative_label: 0})
    known = target.notna()

    data = pd.DataFrame({
        "text": df.loc[known, text_column].map(clean_text),
        "label": target[known].astype(int),
    })

    non_empty = data["text"].str.len() > 0
    data = data[non_empty]

    rows_before_dedup = len(data)
    data = data.drop_duplicates(subset="text", keep="first").reset_index(drop=True)

    stats = PrepareStats(
        input_rows=len(df),
        unknown_label_rows=int((~known).sum()),
        empty_text_rows=int((~non_empty).sum()),
        duplicate_rows=rows_before_dedup - len(data),
        output_rows=len(data),
        phishing_ratio=float(data["label"].mean()) if len(data) else 0.0,
    )
    return data, stats
