# Phishing Email Detector: MLOps home assignment

Timofejs Rimensons · MLOps 2026–2027 · source code: https://github.com/Timofejs-Rimensons/phishing_detector

> Lines starting with **TODO** are placeholders: replace them with your numbers and screenshots
> (store the images in `report/screenshots/`), then export this file to PDF.

## 1. Project and data

### The project

Phishing emails are still the most common way into a company network. New campaigns appear every week, so a
detector that is trained once and never updated slowly becomes useless. That makes phishing detection a good MLOps
project: the value is not only in the model, but in being able to **retrain, check and redeploy it automatically**
whenever new labelled emails arrive.

The project trains a classifier that reads the text of an email and returns whether it is phishing, with a
probability. The model is trained in **Azure Machine Learning**, served by a **FastAPI** API in a **Docker** image, and
runs on **Kubernetes**. **GitHub Actions** connects all steps.

### The data

- **Source**: Kaggle, *Phishing Email Detection*: one CSV with the columns `Email Text` and `Email Type`
  (`Safe Email` or `Phishing Email`).
- **Size**: TODO rows, TODO % phishing (from the dataprep metrics in Azure ML).
- **Why it fits MLOps**: it is real, labelled text with a binary target, and it is easy to imagine new labelled
  emails arriving every week (users clicking "Report phishing"). To show that update, the dataset is split into
  two batches with the same class ratio: **version 1** (70 %) is used first, and **version 2** (all rows) plays the
  role of newer data (`scripts/make_batches.py`).

### Data processing

The `dataprep` component (`components/dataprep/code/`) turns the raw CSV into the transformed dataset:

1. Map the labels to a binary target: `Phishing Email` → 1, `Safe Email` → 0. Rows with another or no label are dropped.
2. Clean every email with `clean_text()`: unescape HTML, remove tags (but keep one `urltoken` per link inside a tag),
   replace URLs with `urltoken` and email addresses with `emailtoken`, lowercase the text and collapse whitespace.
   Links are replaced, not deleted, because "this email contains a link" is a strong phishing signal.
3. Drop empty emails and exact duplicates.

The **same `cleaning.py` file** is copied into the API image, so training and serving clean text identically.

### The model

A scikit-learn `Pipeline` of a **TF-IDF vectoriser** (words and word pairs, up to 50 000 features) and a
**logistic regression** (`class_weight="balanced"`). It trains in seconds on a CPU, gives a calibrated-enough
probability for the API, and is a strong baseline for spam and phishing text. A transformer model would be a bit
more accurate, but needs a GPU and would make training and the image much more expensive, which is the wrong trade-off
for a pipeline that retrains automatically on student credits.

| Metric (test set, data v1) | Value |
|---|---|
| Accuracy | TODO |
| Precision | TODO |
| Recall | TODO |
| F1 | TODO |
| ROC AUC | TODO |

## 2. Cloud AI: Azure Machine Learning

The Azure ML part has the same structure as the course labs: `ai-pipeline.yaml`, one folder per component under
`components/` (`<step>.yaml`, `conda.yaml`, `code/`), `environments/` and `computes/`.

| What | Azure ML asset |
|---|---|
| Raw data | data asset `phishing-emails-raw` (versions 1 and 2) |
| Transformed data | data asset `phishing-emails-clean` (same version as the raw data it came from) |
| Environments | `aml-phishing-preprocessing-cli:0.1.0`, `aml-phishing-training-cli:0.1.0` |
| Compute | compute instance `phishing-compute-timofejs` (stops after 30 idle minutes) |
| Pipeline | `dataprep → data_split → training → evaluation → register` |
| Model | `phishing-email-clf`, tagged with `git_sha`, `data_version`, `f1`, `job_name` |

**TODO** screenshot: workspace overview.

**TODO** screenshot: the raw and transformed data assets with their versions (Data → Data assets).

**TODO** screenshot: the completed pipeline graph.

### Logging

Every step logs to the workspace with **MLflow**, which Azure ML connects to the experiment automatically:

- `dataprep`: input rows, rows dropped by reason, output rows, phishing ratio.
- `data_split`: training and testing rows and their phishing ratios.
- `training`: all hyperparameters, training rows and vocabulary size.
- `evaluation`: accuracy, precision, recall, F1, ROC AUC, the confusion matrix image, the classification report and
  `quality_gate_passed`.

All steps also write progress messages with Python `logging`, visible under *Outputs + logs* of each step.

**TODO** screenshot: metrics and confusion matrix of the evaluation step.

**TODO** screenshot: the logs of a step (`user_logs/std_log.txt`).

### Quality gate and registration

The evaluation step only copies the model to its `approved_model` output when the test F1 is at least `min_f1` (0.90)
and not more than 0.01 below the F1 of the model currently in production. Otherwise the step fails, so the
`register` step (the `register_model` component from the Azure ML registry, as in the labs) never runs and nothing is
registered.

**TODO** screenshot: the model registry with versions and tags.

## 3. FastAPI: using the model

The API (`api/app/`) loads the registered model when it starts and offers:

| Endpoint | What it does |
|---|---|
| `POST /predict` | `{"email_text": "..."}` → `{"label": "phishing", "probability_phishing": 0.97, "model_version": "3"}` |
| `POST /predict/batch` | up to 100 emails at once, answers in the same order |
| `GET /health` | `200` when the model is loaded, `503` otherwise (used by Kubernetes) |
| `GET /version` | API version, model name and version, data version, git commit |
| `GET /docs` | interactive documentation with example emails |

Example:

```bash
curl -X POST http://localhost:8080/predict -H "Content-Type: application/json" \
  -d '{"email_text": "Your account is locked. Verify your password at http://secure-bank-login.example/verify"}'
```

TODO: paste the real response.

**TODO** screenshot: `/docs` with an example request and its response.

Invalid input (empty text, more than 100 000 characters, more than 100 emails) gets a `422` with a clear message.
Every prediction is logged as one JSON line (label, probability, model version, latency) **without the email text**,
so the logs contain no private mail.

### Integration in a company

*Fictional company: TODO pick a name, e.g. a mid-sized insurance company with 800 employees on its own mail server.*

1. **Mail gateway**: every incoming email passes the company's mail gateway. The gateway sends the text to
   `POST /predict` on the Kubernetes endpoint. Emails with `probability_phishing ≥ 0.9` are quarantined, and those
   between 0.5 and 0.9 get a red "possible phishing" banner.
2. **Mail-client add-in**: a "Check this email" button in the mail client calls the same endpoint and shows the result.
3. **Security dashboard**: the SOC team sends the reported emails in batches to `/predict/batch` to sort them.

Because the API is a plain HTTP/JSON service in Kubernetes, every system that can make an HTTP call can use it.
`/version` tells the security team exactly which model made a decision.

### Updating the project with newer data

1. Employees click "Report phishing" or "Not phishing". The security team confirms the label, and the confirmed emails are added to the dataset.
2. The new CSV is registered as the next version of `phishing-emails-raw` (`scripts/register_raw_data.ps1`).
3. Either the version pinned in `ai-pipeline.yaml` is bumped in git (a reviewed change), or the **weekly scheduled run** notices on its own that a newer data version exists.
4. The workflow retrains on Azure ML, the quality gate compares the new model with production, the passing model is
   registered and tagged, a new image `<api>-m<model>` is built, smoke-tested and rolled out to Kubernetes.

**TODO** evidence of the v1 → v2 update: the workflow run, model version 2 tagged `data_version=2`, and `/version` on the cluster.

## 4. Kubernetes

The API runs on Docker Desktop Kubernetes in the namespace `phishing` (`k8s/`):

- **Deployment** with readiness and liveness probes on `/health`. A pod that has not loaded its model gets no traffic and is restarted.
- **Rolling updates** with `maxUnavailable: 0`: a new version only replaces the old pods once it is ready, so there is no downtime.
- **Automatic rollback**: `scripts/deploy_k8s.ps1` waits for the rollout and runs `kubectl rollout undo` if the new version does not become ready.
- **HorizontalPodAutoscaler**: 2 to 5 replicas at 70 % CPU, with metrics-server installed.
- **ConfigMap** for the decision threshold and log level, so they change without rebuilding the image.
- **Security**: the container runs as a non-root user, and resource requests and limits are set.
- **Service** of type LoadBalancer: the API is reachable at `http://localhost:8080`.

**TODO** screenshot: `kubectl get all -n phishing`.

**TODO** screenshot: a rolling update (`kubectl rollout history`) and a rollback.

**TODO** screenshot: the HPA scaling up under load (`kubectl get hpa -n phishing -w`).

## 5. Automation: GitHub Actions

`.github/workflows/mlops.yml` automates everything from a commit to a running API:

| Job | When it runs |
|---|---|
| `changes` | always: decides which stages are needed and writes the decision to the run summary |
| `test` | always: unit tests for the cleaning, the data preparation, the quality gate, the new-data check and the API |
| `new_data` | weekly schedule: is there a raw data version newer than the production model's? |
| `train` | only when the pipeline, components, environments or the data version changed, when forced, or when the weekly check finds new data |
| `build` | after a new model, after API or Kubernetes changes, or on a manual run |
| `deploy` | after a build, on the self-hosted runner on my PC |

**Dynamic pipeline**:

- A push to a `feat-*` branch only runs the tests.
- A README change runs no cloud stage.
- An API change skips training and rebuilds the image with the current model.
- The weekly run skips everything when there is no new data.

**Checks** that stop the pipeline:

- the unit tests;
- the quality gate in Azure ML;
- the image smoke test;
- an image tag that already exists while the API code changed (forces an API version bump);
- the Kubernetes rollout.

**Version control**:

| What | How it is versioned |
|---|---|
| Code | git, on feature branches merged into `dev` |
| Data | Azure ML data asset versions, pinned in `ai-pipeline.yaml` |
| Model | registry versions, tagged with the git commit and the data version |
| API image | `ghcr.io/timofejs-rimensons/phishing-api:<api_version>-m<model_version>`; tags are never overwritten |

**TODO** screenshot: a run where every stage ran, ending in a deploy.

**TODO** screenshot: a run with skipped stages (for example a README-only change).

**TODO** screenshot: a run stopped by the quality gate (`min_f1 = 0.999`).

## 6. Limitations and what I would do next

- The Kaggle dataset is public and older, so real phishing today may look different. The newer-data flow is the
  answer, but it needs real reported emails.
- Kubernetes runs on my own PC, so deployment only happens while it is on. In a company this would be a managed cluster.
- A next step would be monitoring: logging the predicted phishing ratio per day and raising an alert when it drifts.
