# Proposal

## Why

The MLOps home assignment asks for an end-to-end, automated ML project: cloud training on Azure Machine Learning, a FastAPI model served with Docker and Kubernetes, CI/CD automation and a report. The rubric gives 15 points across four criteria (project & data explanation, Cloud AI, FastAPI/Kubernetes, Automation), and this change aims for full marks on each. The project folder is currently empty (only OpenSpec scaffolding), so everything is built from scratch.

The chosen use case is **phishing email detection** on the Kaggle *Phishing Email Detection* dataset (email text labelled `Safe Email` / `Phishing Email`). Phishing is a valid MLOps problem: new phishing campaigns appear constantly, so the model must be retrained on newer data and redeployed without manual work. That makes the update and automation stories in the rubric concrete.

## What Changes

- Add a data preparation stage that cleans the raw email text, maps labels to `0/1`, removes empty and duplicate rows, and stores both the raw and the **transformed** dataset as versioned Azure ML data assets.
- Add an Azure ML pipeline with the same structure as the lab12 assignment (`ai-pipeline.yaml`, `components/<step>/code`, `environments/`, `computes/`): dataprep → data_split → training → evaluation → register. It trains a TF-IDF + Logistic Regression text classifier, **logs parameters, metrics and artifacts with MLflow to the Azure ML workspace**, blocks weak models with a quality gate in the evaluation step, and registers passing models with the registry `register_model` component, tagged with version and lineage.
- Add a FastAPI service that loads the registered model and exposes `/predict`, `/predict/batch`, `/health` and `/version`, with OpenAPI docs.
- Add a Docker image for the API and Kubernetes manifests (namespace, Deployment with probes and resource limits, Service, HorizontalPodAutoscaler) for Docker Desktop's built-in Kubernetes.
- Add a GitHub Actions workflow that:
  - runs on push, on a schedule and on manual dispatch;
  - detects what changed and skips unneeded stages (for example, skips training when only API code changed);
  - submits the Azure ML pipeline using version-pinned code, data and environment;
  - applies a metric quality gate before registering or deploying a model;
  - builds a semantically versioned API image, pushes it to GitHub Container Registry, and automatically rolls it out to the local Kubernetes cluster through a self-hosted runner, rolling back if the rollout fails.
- Add a simulated "newer data" flow: the dataset is split into an initial batch (data v1) and a later batch, which is appended as data v2 to show retraining end to end.
- Add the written report (English by default) covering the project, the data, the model, Azure screenshots, the API and how to integrate it into a fictional company, updating with newer data, the Kubernetes extras and the automation.

## Capabilities

### New Capabilities
- `email-data-preparation`: Ingesting the raw Kaggle email dataset, cleaning and transforming the text, splitting it, and versioning raw and transformed data as Azure ML data assets, including the newer-data batches.
- `model-training`: The Azure ML training pipeline, its MLflow logging to the workspace, evaluation, the metric quality gate, and model registration with version and lineage tags.
- `phishing-prediction-api`: The FastAPI service contract: request and response schemas, prediction, batch prediction, health and version endpoints, and input validation.
- `model-serving-deployment`: Packaging the API and model as a versioned Docker image, and running it on local Kubernetes with probes, scaling, rolling updates and rollback.
- `mlops-automation`: The GitHub Actions workflow: triggers, change detection and stage skipping, Azure pipeline submission, gating, image versioning and automatic redeployment to the local cluster.
- `project-report`: The hand-in report and source bundle that explain the project, the data, the Azure usage, the API integration, retraining with newer data, Kubernetes and automation, matching the rubric.

### Modified Capabilities
<!-- None: no existing specs in this project. -->

## Impact

- **New code**: everything is new. This includes Python sources for the pipeline components and the API, Azure ML YAML (environment, compute, components, pipeline), a Dockerfile, Kubernetes manifests, the GitHub Actions workflow, helper scripts, tests and the report.
- **External systems**: an Azure subscription with an Azure ML workspace, a compute instance (or cluster) and default blob storage; the public GitHub repository `Timofejs-Rimensons/phishing_detector` (integration branch `dev`, one `feat-*` branch per task group) with Actions, GHCR and a self-hosted runner on the student's Windows PC; Docker Desktop with Kubernetes enabled; a Kaggle account for the one-time dataset download.
- **Secrets**: Azure credentials (service principal or OIDC) and GHCR access stored as GitHub secrets, never in the repo.
- **Cost**: the compute stops when idle, and the model is a CPU-only scikit-learn model, to save Azure credits.
- **Out of scope**: the optional results database, a GPU or transformer model, and any cloud-hosted Kubernetes such as AKS.
