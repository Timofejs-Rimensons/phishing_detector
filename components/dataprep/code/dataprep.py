import argparse
import logging
import os
from dataclasses import asdict

import mlflow
import pandas as pd

from prepare import prepare_dataframe


def main():
    """Cleans the raw Kaggle emails and writes the transformed dataset (text, label)."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str, dest="data", help="Path to the raw CSV file")
    parser.add_argument("--output_data", type=str, dest="output_data", help="Folder to write the cleaned CSV to")
    parser.add_argument("--text_column", type=str, dest="text_column", default="Email Text", help="Column with the email text")
    parser.add_argument("--label_column", type=str, dest="label_column", default="Email Type", help="Column with the label")
    parser.add_argument("--positive_label", type=str, dest="positive_label", default="Phishing Email", help="Label value that means phishing (1)")
    parser.add_argument("--negative_label", type=str, dest="negative_label", default="Safe Email", help="Label value that means safe (0)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger = logging.getLogger("dataprep")

    print(" ".join(f"{k}={v}" for k, v in vars(args).items()))

    df = pd.read_csv(args.data)
    logger.info("Read %d rows with columns %s", len(df), list(df.columns))

    data, stats = prepare_dataframe(df, args.text_column, args.label_column, args.positive_label, args.negative_label)
    logger.info("Preparation stats: %s", asdict(stats))
    mlflow.log_metrics(asdict(stats))

    os.makedirs(args.output_data, exist_ok=True)
    output_file = os.path.join(args.output_data, "emails_clean.csv")
    data.to_csv(output_file, index=False)
    logger.info("Wrote %d cleaned rows to %s", len(data), output_file)


if __name__ == "__main__":
    main()
