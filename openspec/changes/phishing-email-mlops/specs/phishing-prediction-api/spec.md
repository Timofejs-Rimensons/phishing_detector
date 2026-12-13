# Spec Delta

## Purpose

Exposes the trained phishing classifier as an HTTP API, so other software (mail gateways, mail clients, security tooling) can send email text and get a phishing verdict back.

## ADDED Requirements

### Requirement: Single email prediction
The API SHALL expose `POST /predict`. It accepts a JSON body `{"email_text": "<string>"}` and returns `200` with `{"label": "phishing" | "safe", "probability_phishing": <float 0..1>, "model_version": "<string>"}`. The label SHALL be `phishing` when the probability is at least the decision threshold (default 0.5).

#### Scenario: Phishing email
- **WHEN** a client posts an email asking the user to verify their bank password at a suspicious link
- **THEN** the response is `200` with `label` `phishing` and `probability_phishing` of at least 0.5

#### Scenario: Safe email
- **WHEN** a client posts an ordinary meeting-reschedule email
- **THEN** the response is `200` with `label` `safe` and `probability_phishing` below 0.5

### Requirement: Input text is cleaned like training data
The API SHALL apply the same text cleaning as data preparation before scoring.

#### Scenario: Equivalent inputs
- **WHEN** two requests differ only in letter case and extra whitespace
- **THEN** both return the same `probability_phishing`

### Requirement: Batch prediction
The API SHALL expose `POST /predict/batch`. It accepts `{"emails": ["<string>", ...]}` with 1 to 100 items and returns `{"predictions": [...]}`: one prediction object per email, in the same order as the input.

#### Scenario: Batch of three
- **WHEN** a client posts three emails
- **THEN** the `predictions` list contains three prediction objects, in input order

#### Scenario: Batch too large
- **WHEN** a client posts 101 emails
- **THEN** the response is `422` and no predictions are returned

### Requirement: Invalid input is rejected
The API SHALL return `422` with a validation error message when `email_text` is missing, is not a string, is empty or whitespace only, or is longer than 100,000 characters.

#### Scenario: Empty text
- **WHEN** a client posts `{"email_text": "   "}`
- **THEN** the response is `422` and the body explains that the text must not be empty

### Requirement: Health endpoint
The API SHALL expose `GET /health`. It returns `200` with `{"status": "ok"}` only when the model is loaded and can score. Otherwise it returns `503`.

#### Scenario: Model loaded
- **WHEN** the service has started and loaded the model
- **THEN** `GET /health` returns `200`

#### Scenario: Model missing
- **WHEN** the model file cannot be loaded at startup
- **THEN** `GET /health` returns `503`

### Requirement: Version endpoint
The API SHALL expose `GET /version`. It returns the API's semantic version, the model name, the model registry version, the data version the model was trained on, and the git commit SHA of the build.

#### Scenario: Version lookup
- **WHEN** a client calls `GET /version` on a deployment built from API version `1.2.0` with model version `3`
- **THEN** the response contains `api_version` `1.2.0` and `model_version` `3`, plus the data version and git SHA

### Requirement: Interactive API documentation
The API SHALL serve interactive OpenAPI documentation at `/docs`. The documentation SHALL include example request bodies for the prediction endpoints.

#### Scenario: Opening docs
- **WHEN** a user opens `/docs` in a browser
- **THEN** all endpoints are listed with request and response schemas, and an example email can be sent from the page

### Requirement: Predictions are logged without storing email content
The API SHALL log one line per prediction with a timestamp, the label, the probability, the model version and the latency. It SHALL NOT log the email text.

#### Scenario: Log line after prediction
- **WHEN** a prediction is served
- **THEN** the container log contains the label, probability, model version and latency, and does not contain the submitted text
