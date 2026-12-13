# Spec Delta

## Purpose

Defines the hand-in deliverables, the report and the source code bundle, so they give graders evidence for every rubric criterion of the MLOps home assignment.

## ADDED Requirements

### Requirement: Project and data explanation
The report SHALL explain the project (the problem, the chosen model and why) and the data (source, size, columns, label distribution, cleaning and transformation steps, and why the data suits an MLOps project).

#### Scenario: Grader checks the first criterion
- **WHEN** a grader reads the project and data sections
- **THEN** both the project and the data are explained, including how the data is processed for the model

### Requirement: Cloud AI evidence
The report SHALL include screenshots, each with an explanation, that show: the Azure ML workspace, the raw and transformed data assets with their versions, a completed pipeline job graph, the compute cluster, the logged metrics and confusion matrix of a run, the step logs, and the registered model versions with their tags.

#### Scenario: Grader checks Cloud AI evidence
- **WHEN** a grader looks at the Cloud AI section
- **THEN** there is a screenshot showing data storage, transformed data storage, model training and Azure logging

### Requirement: API usage and integration explanation
The report SHALL explain how to call the API (endpoints, example request and response), show it running, and describe how it fits into the existing software of a fictional company. For example, a mail gateway or mail-client add-in calls the Kubernetes endpoint and quarantines or flags emails classified as phishing.

#### Scenario: Grader checks API criterion
- **WHEN** a grader reads the API section
- **THEN** it shows a working request and response, and explains usage and integration in a company context

### Requirement: Updating with newer data explanation
The report SHALL explain how the project is updated with newer data: where new labelled emails come from (for example, emails users report as phishing), how they become a new data version, and how that triggers retraining, gating and redeployment. It SHALL include evidence of the data v1 to v2 update.

#### Scenario: Grader checks update story
- **WHEN** a grader reads the update section
- **THEN** it describes the full path from new data to a redeployed model, with evidence of a v2 model serving on the cluster

### Requirement: Kubernetes explanation
The report SHALL describe the Kubernetes setup and the extras it uses (replicas, probes, rolling updates, rollback, autoscaling, ConfigMap), with screenshots of the running resources.

#### Scenario: Grader checks Kubernetes usage
- **WHEN** a grader reads the Kubernetes section
- **THEN** there is evidence of the API running on Kubernetes, and each extra is explained

### Requirement: Automation explanation
The report SHALL explain the CI/CD workflow: triggers, change detection and skipped stages, the quality gate, version control of code, data, model and API image, and automatic redeployment. It SHALL include screenshots of workflow runs with both executed and skipped stages.

#### Scenario: Grader checks automation
- **WHEN** a grader reads the automation section
- **THEN** there is evidence of an error-free run, a run with skipped stages, and an automatic redeployment to the local cluster

### Requirement: Source code hand-in
The source code SHALL be delivered as a `.zip` of the repository. The zip SHALL exclude datasets, model binaries, virtual environments and secrets, and SHALL include a README with setup and run instructions.

#### Scenario: Building the zip
- **WHEN** the hand-in zip is created
- **THEN** it contains the source, configuration, workflow, manifests, report and README, and no data files, model files or credentials
