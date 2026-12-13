import argparse
import json
import logging
import os
from datetime import datetime, timezone
from glob import glob

import joblib
import mlflow
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def build_pipeline(max_features: int, ngram_max: int, min_df: int, c_value: float, max_iter: int, seed: int) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, ngram_max), max_features=max_features, min_df=min_df, sublinear_tf=True)),
        ("classifier", LogisticRegression(C=c_value, class_weight="balanced", max_iter=max_iter, random_state=seed)),
    ])


def main():
    """Trains the TF-IDF + Logistic Regression phishing classifier and saves it with its metadata."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--training_folder", type=str, dest="training_folder", help="Folder with train.csv")
    parser.add_argument("--output_folder", type=str, dest="output_folder", help="Folder to save model.joblib and metadata.json to")
    parser.add_argument("--max_features", type=int, dest="max_features", default=50000, help="Maximum TF-IDF vocabulary size")
    parser.add_argument("--ngram_max", type=int, dest="ngram_max", default=2, help="Largest word n-gram, 2 means unigrams and bigrams")
    parser.add_argument("--min_df", type=int, dest="min_df", default=2, help="Ignore words that appear in fewer emails than this")
    parser.add_argument("--c_value", type=float, dest="c_value", default=4.0, help="Inverse regularisation strength of the logistic regression")
    parser.add_argument("--max_iter", type=int, dest="max_iter", default=1000, help="Maximum solver iterations")
    parser.add_argument("--seed", type=int, dest="seed", default=42, help="Random seed")
    parser.add_argument("--model_name", type=str, dest="model_name", default="phishing-email-clf", help="Name stored in the model metadata")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger = logging.getLogger("training")

    print(" ".join(f"{k}={v}" for k, v in vars(args).items()))

    files = sorted(glob(os.path.join(args.training_folder, "*.csv")))
    training = pd.concat([pd.read_csv(file) for file in files], ignore_index=True)
    texts = training["text"].fillna("").astype(str)
    labels = training["label"].astype(int)
    logger.info("Training on %d emails, phishing ratio %.3f", len(training), labels.mean())

    hyperparameters = {
        "max_features": args.max_features,
        "ngram_max": args.ngram_max,
        "min_df": args.min_df,
        "c_value": args.c_value,
        "max_iter": args.max_iter,
        "seed": args.seed,
    }
    mlflow.log_params(hyperparameters)

    model = build_pipeline(**hyperparameters)
    model.fit(texts, labels)

    vocabulary_size = len(model.named_steps["tfidf"].vocabulary_)
    mlflow.log_metrics({"training_rows": len(training), "vocabulary_size": vocabulary_size})
    logger.info("Vocabulary size: %d", vocabulary_size)

    os.makedirs(args.output_folder, exist_ok=True)
    joblib.dump(model, os.path.join(args.output_folder, "model.joblib"))

    metadata = {
        "model_name": args.model_name,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_rows": len(training),
        "hyperparameters": hyperparameters,
        "sklearn_version": sklearn.__version__,
    }
    with open(os.path.join(args.output_folder, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    logger.info("Saved model and metadata to %s", args.output_folder)


if __name__ == "__main__":
    main()
