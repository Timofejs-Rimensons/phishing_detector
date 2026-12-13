import argparse
import os

import pandas as pd
from sklearn.model_selection import train_test_split


def make_batches(df: pd.DataFrame, label_column: str, first_batch_percentage: int, seed: int):
    labels = df[label_column].fillna("missing")
    batch_1, batch_2 = train_test_split(
        df,
        train_size=first_batch_percentage / 100,
        stratify=labels,
        random_state=seed,
    )
    full = pd.concat([batch_1, batch_2])
    return batch_1, batch_2, full


def main():
    """Splits the Kaggle CSV into an initial batch (data v1) and a later batch, so a data update can be shown."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, dest="input", required=True, help="Path to the Kaggle Phishing Email Detection CSV")
    parser.add_argument("--output_folder", type=str, dest="output_folder", default="data", help="Folder to write batch1.csv, batch2.csv and v2_full.csv to")
    parser.add_argument("--first_batch_percentage", type=int, dest="first_batch_percentage", default=70, help="Percentage of rows in the first batch (data v1)")
    parser.add_argument("--label_column", type=str, dest="label_column", default="Email Type", help="Column with the label, used to keep the class ratio in both batches")
    parser.add_argument("--seed", type=int, dest="seed", default=42, help="Random seed for the split")
    args = parser.parse_args()

    print(" ".join(f"{k}={v}" for k, v in vars(args).items()))

    df = pd.read_csv(args.input)
    print("Input rows:", len(df))

    batch_1, batch_2, full = make_batches(df, args.label_column, args.first_batch_percentage, args.seed)

    os.makedirs(args.output_folder, exist_ok=True)
    for file_name, frame in [("batch1.csv", batch_1), ("batch2.csv", batch_2), ("v2_full.csv", full)]:
        path = os.path.join(args.output_folder, file_name)
        frame.to_csv(path, index=False)
        ratios = frame[args.label_column].value_counts(normalize=True).round(3).to_dict()
        print(f"{path}: {len(frame)} rows, label ratios {ratios}")


if __name__ == "__main__":
    main()
