# Spec Delta

## Purpose

Automates the whole MLOps loop with CI/CD, from version-controlled code, data and model to a running API on local Kubernetes. Stages are skipped when they are not needed, and models are only promoted when they pass checks.

## ADDED Requirements

### Requirement: Workflow triggers
The CI/CD workflow SHALL run the full pipeline on pushes to `dev`, on manual dispatch and on a weekly schedule. Manual dispatch SHALL accept inputs to force training, to skip deployment, and to set the minimum F1. The workflow SHALL NOT be triggered by pull requests.

#### Scenario: Manual run with forced training
- **WHEN** a user starts the workflow manually with "force training" enabled
- **THEN** the Azure ML pipeline is submitted, even if no training-related files changed

#### Scenario: Pull request from a fork
- **WHEN** someone opens a pull request against the repository
- **THEN** no workflow job runs, and nothing reaches the self-hosted runner

### Requirement: Feature branch pushes run tests only
A push to a `feat-*` branch SHALL run the unit tests and SHALL skip every cloud, build and deploy stage.

#### Scenario: Push to a feature branch
- **WHEN** a commit is pushed to `feat-prediction_api`
- **THEN** the test job runs, and the train, build and deploy jobs are skipped

### Requirement: Cloud stages stay off until set up
Stages that need Azure credentials SHALL run only when the repository variable `MLOPS_ENABLED` is `true`, and the deploy stage only when `DEPLOY_ENABLED` is `true`. While a stage is switched off, it is skipped, not failed.

#### Scenario: Fresh repository without secrets
- **WHEN** code is pushed to `dev` before the Azure and runner setup is done
- **THEN** the test job runs, and the cloud, build and deploy jobs are skipped, without errors

### Requirement: Pipeline runs on version-controlled inputs
Every training run started by a push or dispatch SHALL use the code from the triggering commit, the raw data version pinned in the pipeline definition, and explicitly versioned environments. The run SHALL record these versions on the resulting model.

#### Scenario: Data version bump
- **WHEN** a commit changes the pinned data version from `1` to `2`
- **THEN** the workflow submits a pipeline on raw data version `2`, and the registered model is tagged `data_version=2` and with that commit's SHA

### Requirement: Stages run only when needed
On `dev`, the workflow SHALL detect what changed and skip stages that are not needed:
- **Training** runs only when the pipeline definition, components, environments or computes change, or when training is forced.
- **Image build and deploy** run when training produced a new model, when API or Kubernetes files changed, or on manual dispatch.
- **Documentation-only** changes run only the tests.

#### Scenario: API-only change
- **WHEN** a commit on `dev` only changes API code
- **THEN** training is skipped, and a new image is built from the API code and the current production model version, then deployed

#### Scenario: Docs-only change
- **WHEN** a commit on `dev` only changes the report or README
- **THEN** the training, build and deploy stages are all skipped

### Requirement: Scheduled run retrains only on new data
The scheduled run SHALL compare the newest raw data asset version in the workspace with the data version of the current production model. It SHALL start training only when newer data exists, and then train on that newest version.

#### Scenario: No new data
- **WHEN** the weekly run finds that the production model was trained on the newest data version
- **THEN** training, build and deploy are skipped, and the run summary says no new data was found

#### Scenario: New data uploaded
- **WHEN** the weekly run finds raw data version `3` while the production model was trained on version `2`
- **THEN** a pipeline runs on version `3`

### Requirement: Quality gate blocks promotion
A failing quality gate SHALL stop registration, image build and deployment, and SHALL mark the workflow run as failed with a summary pointing to the evaluation step.

#### Scenario: Gate failure
- **WHEN** the new model's F1 is below `min_f1`
- **THEN** no model version is registered, no image is pushed, the cluster keeps running the previous version, and the run summary reports the failed pipeline job

### Requirement: Tests and checks run before deployment
The workflow SHALL run unit tests (text cleaning, data preparation, quality gate, new-data check and API endpoints) and a smoke test of the built image (start the container and call `/health`, `/version` and `/predict`) before any deployment. A failure SHALL stop the deployment.

#### Scenario: Failing API test
- **WHEN** an API unit test fails
- **THEN** no image is pushed and nothing is deployed

### Requirement: Automatic deployment to local Kubernetes
After a successful build, the workflow SHALL update the local Kubernetes cluster to the new image tag without manual steps, wait for the rollout to finish, and verify the deployed version through `GET /version`. A failed rollout SHALL be rolled back automatically.

#### Scenario: New model reaches the cluster
- **WHEN** a pushed commit bumps the data version and the new model passes the gate
- **THEN** without any manual action, the cluster ends up serving the new image, and `GET /version` on the local address reports the new model version

### Requirement: Secrets are not stored in the repository
Cloud credentials and registry tokens SHALL be provided to the workflow as CI secrets or the built-in workflow token. They SHALL NOT appear in repository files or workflow logs.

#### Scenario: Repository scan
- **WHEN** the repository files are searched for credentials
- **THEN** no Azure keys, client secrets or registry tokens are found

### Requirement: Run summary
Each workflow run SHALL publish a summary listing which stages ran or were skipped and why, the data version, the model version and metrics, and the deployed image tag.

#### Scenario: Reading the summary
- **WHEN** a user opens a finished workflow run
- **THEN** the summary shows the stage decisions, the data and model versions, the F1 score and the deployed image tag
