import json

import joblib
import pytest
from fastapi.testclient import TestClient
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.main import app as fastapi_app

PHISHING_TRAINING = [
    "verify your password now at urltoken",
    "your account is locked click urltoken to verify",
    "urgent update your bank password at urltoken",
    "confirm your account login details at urltoken",
    "you won a prize claim your reward at urltoken",
    "security alert verify your account password urltoken",
]
SAFE_TRAINING = [
    "the meeting moved to thursday afternoon",
    "please review the attached project report",
    "lunch with the team at noon tomorrow",
    "the sprint review notes are in the shared folder",
    "can you send me the slides for the lecture",
    "thanks for the feedback on the design document",
]


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    path = tmp_path_factory.mktemp("model")
    model = Pipeline([
        ("tfidf", TfidfVectorizer(sublinear_tf=True)),
        ("classifier", LogisticRegression(C=10.0, random_state=42)),
    ])
    model.fit(PHISHING_TRAINING + SAFE_TRAINING, [1] * len(PHISHING_TRAINING) + [0] * len(SAFE_TRAINING))
    joblib.dump(model, path / "model.joblib")
    (path / "metadata.json").write_text(json.dumps({"model_name": "phishing-email-clf"}))
    return path


@pytest.fixture
def client(model_dir, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(model_dir))
    monkeypatch.setenv("MODEL_VERSION", "7")
    monkeypatch.setenv("DATA_VERSION", "2")
    monkeypatch.setenv("GIT_SHA", "abc1234")
    monkeypatch.setenv("THRESHOLD", "0.5")
    with TestClient(fastapi_app) as test_client:
        yield test_client


@pytest.fixture
def client_without_model(tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    with TestClient(fastapi_app) as test_client:
        yield test_client
