import logging
from pathlib import Path

PHISHING_EMAIL = "Dear customer, VERIFY your account PASSWORD now at http://evil.example/login"
SAFE_EMAIL = "Hi all, the meeting moved to Thursday. Please review the attached project report."


def test_phishing_email_is_flagged(client):
    response = client.post("/predict", json={"email_text": PHISHING_EMAIL})
    assert response.status_code == 200
    body = response.json()
    assert body["label"] == "phishing"
    assert body["probability_phishing"] >= 0.5
    assert body["model_version"] == "7"


def test_safe_email_is_not_flagged(client):
    body = client.post("/predict", json={"email_text": SAFE_EMAIL}).json()
    assert body["label"] == "safe"
    assert body["probability_phishing"] < 0.5


def test_case_and_whitespace_do_not_change_the_score(client):
    first = client.post("/predict", json={"email_text": "verify your password now"}).json()
    second = client.post("/predict", json={"email_text": "  VERIFY   your\n PASSWORD now "}).json()
    assert first["probability_phishing"] == second["probability_phishing"]


def test_batch_keeps_the_input_order(client):
    response = client.post("/predict/batch", json={"emails": [PHISHING_EMAIL, SAFE_EMAIL, PHISHING_EMAIL]})
    assert response.status_code == 200
    labels = [prediction["label"] for prediction in response.json()["predictions"]]
    assert labels == ["phishing", "safe", "phishing"]


def test_batch_of_101_is_rejected(client):
    response = client.post("/predict/batch", json={"emails": [SAFE_EMAIL] * 101})
    assert response.status_code == 422


def test_empty_batch_is_rejected(client):
    assert client.post("/predict/batch", json={"emails": []}).status_code == 422


def test_blank_text_is_rejected_with_a_message(client):
    response = client.post("/predict", json={"email_text": "   "})
    assert response.status_code == 422
    assert "must not be empty" in response.text


def test_missing_non_string_and_too_long_text_are_rejected(client):
    assert client.post("/predict", json={}).status_code == 422
    assert client.post("/predict", json={"email_text": 123}).status_code == 422
    assert client.post("/predict", json={"email_text": "a" * 100_001}).status_code == 422


def test_health_is_ok_when_the_model_is_loaded(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_and_predict_return_503_without_a_model(client_without_model):
    assert client_without_model.get("/health").status_code == 503
    assert client_without_model.post("/predict", json={"email_text": SAFE_EMAIL}).status_code == 503


def test_version_reports_api_model_data_and_git_versions(client):
    expected_api_version = (Path(__file__).resolve().parents[1] / "api" / "VERSION").read_text().strip()
    assert client.get("/version").json() == {
        "api_version": expected_api_version,
        "model_name": "phishing-email-clf",
        "model_version": "7",
        "data_version": "2",
        "git_sha": "abc1234",
    }


def test_prediction_log_does_not_contain_the_email_text(client, caplog):
    caplog.set_level(logging.INFO, logger="phishing_api")
    client.post("/predict", json={"email_text": "secret-marker-4711 verify your password"})
    assert '"event": "prediction"' in caplog.text
    assert '"model_version": "7"' in caplog.text
    assert "secret-marker-4711" not in caplog.text


def test_docs_list_every_endpoint_with_examples(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert {"/predict", "/predict/batch", "/health", "/version"} <= set(schema["paths"])
    assert "examples" in schema["components"]["schemas"]["PredictRequest"]
