# Tasks

Code is written and checked by reading. Nothing is run during implementation (the user's coding-mentor rule). The CI `test` job runs `pytest` on every push, and group 10 holds the setup and checks the user runs.

## 1. Repository root (`dev`, no feature branch)

- [x] 1.1 Add the root `.gitignore` (`data/`, `*.csv`, `*.parquet`, `*.joblib`, `*.pkl`, model files, `model_download/`, `eval_out/`, `api/model/`, `mlruns/`, `.venv/`, `.env`, `.worktrees/`, `__pycache__/`) and verify `git status` does not list `.worktrees/` or data files
- [x] 1.2 Add root `.dockerignore` (an allowlist for the API image), `pytest.ini` (pythonpath `. api components/dataprep/code components/evaluation/code scripts`) and `requirements-dev.txt` (pinned test and API dependencies); verify the paths in `pytest.ini` match the design layout
- [x] 1.3 Commit the root files and the OpenSpec plan on `dev`, run the pre-push check and `git push -u origin dev`; verify `dev` is the default branch on GitHub

## 2. Azure setup files (`feat-azure_setup`)

- [x] 2.1 Create the `feat-azure_setup` worktree from an up-to-date `dev`
- [x] 2.2 Add `computes/compute.yaml` (lab12 compute instance template) and `computes/cluster.yaml` (amlCompute with min 0 and max 1 nodes); verify both follow the azure-ml-yaml skill layout
- [x] 2.3 Add `components/dataprep/conda.yaml`, `components/training/conda.yaml`, `environments/preprocessing.yaml` and `environments/training.yaml`; verify that each `conda_file` path resolves, the tags match the pins, and the names are `aml-phishing-*-cli` 0.1.0
- [x] 2.4 Add `scripts/setup_azure.ps1` (workspace defaults, compute, environments; skips assets that already exist) and `scripts/register_raw_data.ps1`; verify by reading that every `az ml` call uses the right `--file` path and flags
- [x] 2.5 Add `scripts/make_batches.py` (stratified 70/30 split with seed 42 into `batch1.csv`, `batch2.csv` and `v2_full.csv`); verify by tracing a small example that the row counts add up
- [x] 2.6 Run the pre-push check, merge `feat-azure_setup` into `dev` using the merge sequence, push, and remove the worktree

## 3. Data preparation components (`feat-data_preparation`)

- [x] 3.1 Create the `feat-data_preparation` worktree from an up-to-date `dev`
- [x] 3.2 Add `components/dataprep/code/cleaning.py` (`clean_text`) and `tests/test_cleaning.py` (URL inside and outside tags, email, HTML, case and whitespace, idempotence, non-string input)
- [x] 3.3 Add `components/dataprep/code/prepare.py` (label mapping, cleaning, dropping empty and duplicate rows, stats) and `tests/test_prepare.py`
- [x] 3.4 Add `components/dataprep/code/dataprep.py`, `components/dataprep/dataprep.yaml` and `.amlignore`; verify with the aml-component-yaml self-check (every `${{...}}` declared and used)
- [x] 3.5 Add `components/data_split/code/traintestsplit.py`, `components/data_split/data_split.yaml` and `.amlignore` (stratified split, percentage input, seed 42); verify with the same self-check
- [x] 3.6 Run the pre-push check, merge `feat-data_preparation` into `dev`, push, and remove the worktree

## 4. Training pipeline (`feat-training_pipeline`)

- [x] 4.1 Create the `feat-training_pipeline` worktree from an up-to-date `dev`
- [x] 4.2 Add `components/training/code/train.py`, `components/training/training.yaml` and `.amlignore` (TF-IDF + Logistic Regression Pipeline, MLflow params, `model.joblib` + `metadata.json`); verify with the component self-check
- [x] 4.3 Add `components/evaluation/code/quality_gate.py` and `tests/test_quality_gate.py` (pass, below threshold, regression beyond tolerance, first model)
- [x] 4.4 Add `components/evaluation/code/evaluate.py`, `components/evaluation/evaluation.yaml` and `.amlignore` (metrics, confusion matrix, report, `metrics.json`, approved model copy, exit 1 on gate failure); verify with the component self-check
- [x] 4.5 Add `ai-pipeline.yaml` (lab12 structure: dataprep → data_split → training → evaluation → register with `register_model` 0.0.21, raw data pinned to version 1, outputs `clean_data`, `model`, `evaluation` and `registration_details`); verify that every `${{parent...}}` reference matches a component input or output
- [x] 4.6 Run the pre-push check, merge `feat-training_pipeline` into `dev`, push, and remove the worktree

## 5. Prediction API (`feat-prediction_api`)

- [x] 5.1 Create the `feat-prediction_api` worktree from an up-to-date `dev`
- [x] 5.2 Add `api/VERSION` (`1.0.0`), `api/requirements.txt`, `api/app/schemas.py` and `api/app/model_loader.py`
- [x] 5.3 Add `api/app/main.py` (`/predict`, `/predict/batch`, `/health`, `/version`, a JSON prediction log without text, `THRESHOLD` / `LOG_LEVEL` from the environment)
- [x] 5.4 Add `tests/conftest.py` (a tiny real Pipeline fixture) and `tests/test_api.py` covering every API spec scenario
- [x] 5.5 Add `scripts/smoke_test.py` (starts or targets a container and checks `/health`, `/version` and `/predict`)
- [x] 5.6 Run the pre-push check, merge `feat-prediction_api` into `dev`, push, and remove the worktree

## 6. Docker image (`feat-docker_image`)

- [x] 6.1 Create the `feat-docker_image` worktree from an up-to-date `dev`
- [x] 6.2 Add `api/Dockerfile` (python:3.11-slim, copies `cleaning.py`, the app, `VERSION` and the model; build args `GIT_SHA`, `MODEL_VERSION` and `DATA_VERSION`; UID 10001; port 8000); verify that every `COPY` source is allowed by `.dockerignore`
- [x] 6.3 Run the pre-push check, merge `feat-docker_image` into `dev`, push, and remove the worktree

## 7. Kubernetes deployment (`feat-k8s_deployment`)

- [ ] 7.1 Create the `feat-k8s_deployment` worktree from an up-to-date `dev`
- [ ] 7.2 Add `k8s/namespace.yaml`, `configmap.yaml`, `deployment.yaml` (placeholder `PHISHING_API_IMAGE`, probes, limits, rolling update, non-root, pull secret), `service.yaml` (LoadBalancer 8080) and `hpa.yaml` (2–5 replicas at 70% CPU); verify that the label selectors match across files
- [ ] 7.3 Add `scripts/setup_k8s.ps1` (context, metrics-server with `--kubelet-insecure-tls`, namespace, GHCR pull secret) and `scripts/deploy_k8s.ps1` (substitute the image, apply, rollout status or undo, `/version` check)
- [ ] 7.4 Run the pre-push check, merge `feat-k8s_deployment` into `dev`, push, and remove the worktree

## 8. CI/CD automation (`feat-cicd_automation`)

- [ ] 8.1 Create the `feat-cicd_automation` worktree from an up-to-date `dev`
- [ ] 8.2 Add `scripts/check_new_data.py` (reads the pinned data version from `ai-pipeline.yaml`, compares the newest asset version with the model's data version) and `tests/test_check_new_data.py`
- [ ] 8.3 Add `.github/workflows/mlops.yml` with jobs `changes`, `test`, `new_data`, `train`, `build` and `deploy`, setup gates (`MLOPS_ENABLED`, `DEPLOY_ENABLED`, `AZURE_RUNNER`, `AML_*` variables) and run summaries; verify by reading that every `needs.*.outputs.*` reference exists and that `feat-*` pushes only reach `test`
- [ ] 8.4 Add `scripts/setup_github.ps1` (creates the service principal into `AZURE_CREDENTIALS` and sets the repository variables with `gh`)
- [ ] 8.5 Run the pre-push check, merge `feat-cicd_automation` into `dev`, push, remove the worktree, and check that the `test` job of the `dev` push passed (`gh run list`)

## 9. Report and README (`feat-report`, README on `dev`)

- [ ] 9.1 Create the `feat-report` worktree from an up-to-date `dev`
- [ ] 9.2 Add `report/report.md` (sections for every rubric criterion with screenshot placeholders) and `report/screenshots/.gitkeep`
- [ ] 9.3 Run the pre-push check, merge `feat-report` into `dev`, push, and remove the worktree
- [ ] 9.4 On `dev`, write `README.md` (architecture, step-by-step setup for Azure ML, data, Kubernetes, GitHub CI/CD and the self-hosted runner, the variables table, the data v2 update, the hand-in zip) and push

## 10. Setup and end-to-end verification (run by the user, following the README)

- [ ] 10.1 Create `.venv`, `pip install -r requirements-dev.txt`, run `pytest`; all tests pass
- [ ] 10.2 Run `scripts/setup_azure.ps1`; `az ml compute show` and `az ml environment show` list the compute and both environments (screenshots)
- [ ] 10.3 Download the Kaggle CSV to `data/`, check the header (`Email Text`, `Email Type`), run `scripts/make_batches.py`, then register `batch1.csv` as `phishing-emails-raw` version 1 (screenshot)
- [ ] 10.4 Submit `ai-pipeline.yaml` by hand; the job completes, the model is registered, and metrics, the confusion matrix and logs are visible. Register `phishing-emails-clean` version 1 (screenshots)
- [ ] 10.5 Download the model, run the API locally and try `/docs`; build the image and run `scripts/smoke_test.py` against it
- [ ] 10.6 Enable Kubernetes in Docker Desktop, run `scripts/setup_k8s.ps1` and `scripts/deploy_k8s.ps1`; `http://localhost:8080/version` answers, and the ConfigMap, rolling update, rollback and HPA demos are captured
- [ ] 10.7 Run `scripts/setup_github.ps1` (or the `AZURE_RUNNER=self-hosted` fallback), install the self-hosted runner, set `MLOPS_ENABLED` and `DEPLOY_ENABLED` to `true`, and dispatch the workflow; it deploys `1.0.0-m<N>` to the cluster
- [ ] 10.8 On a `feat-data_update` branch, register `v2_full.csv` as version 2, bump `ai-pipeline.yaml` to `phishing-emails-raw:2`, then merge into `dev`; the workflow trains, gates, registers, builds and deploys without manual steps, and `/version` shows `data_version` 2
- [ ] 10.9 Dispatch with `min_f1=0.999` and check the gate failure path (nothing registered or deployed). Push a README-only change and check that every cloud stage is skipped (screenshots)
- [ ] 10.10 Fill in the report on a `feat-report_evidence` branch with the screenshots, export it to PDF, and build the hand-in zip with `git archive` (no data, models or secrets)

## Workflow follow-up

- Answer the assignment quiz questions (including "What did you learn?" and the three exam questions) in the course platform.
- Optionally record a short demo video of the v1 → v2 update reaching the cluster.
- Archive this OpenSpec change on `dev` after the hand-in.
