import argparse
import logging
import os
from glob import glob

import mlflow
import pandas as pd
from sklearn.model_selection import train_test_split


def main():
    """Splits the cleaned emails into a stratified training and testing set."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str, dest="data", help="Folder with the cleaned CSV from dataprep")
    parser.add_argument("--training_data_output", type=str, dest="training_data_output", help="Folder to write train.csv to")
    parser.add_argument("--testing_data_output", type=str, dest="testing_data_output", help="Folder to write test.csv to")
    parser.add_argument("--split_size", type=int, dest="split_size", help="Percentage to use as testing data")
    parser.add_argument("--seed", type=int, dest="seed", default=42, help="Random seed for the split")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger = logging.getLogger("data_split")

    print(" ".join(f"{k}={v}" for k, v in vars(args).items()))

    files = sorted(glob(os.path.join(args.data, "*.csv")))
    logger.info("Found %d CSV file(s): %s", len(files), files)
    df = pd.concat([pd.read_csv(file) for file in files], ignore_index=True)

    training, testing = train_test_split(
        df,
        test_size=args.split_size / 100,
        stratify=df["label"],
        random_state=args.seed,
    )

    os.makedirs(args.training_data_output, exist_ok=True)
    os.makedirs(args.testing_data_output, exist_ok=True)
    training.to_csv(os.path.join(args.training_data_output, "train.csv"), index=False)
    testing.to_csv(os.path.join(args.testing_data_output, "test.csv"), index=False)

    stats = {
        "training_rows": len(training),
        "testing_rows": len(testing),
        "training_phishing_ratio": float(training["label"].mean()),
        "testing_phishing_ratio": float(testing["label"].mean()),
    }
    logger.info("Split stats: %s", stats)
    mlflow.log_metrics(stats)


if __name__ == "__main__":
    main()
