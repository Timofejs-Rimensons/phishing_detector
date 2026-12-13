# Spec Delta

## Purpose

Trains, evaluates and registers the phishing email classifier in Azure Machine Learning, with every run logged to the workspace and every model traceable to its code and data versions.

## ADDED Requirements

### Requirement: Training runs as an Azure ML pipeline
Model training SHALL run as an Azure ML pipeline job of chained steps (`dataprep`, `data_split`, `training`, `evaluation`, `register`) on Azure ML compute, not on the student's own machine. The raw data asset version SHALL be pinned in the version-controlled pipeline definition.

#### Scenario: Pipeline submission
- **WHEN** the pipeline is submitted with raw data version `N` pinned
- **THEN** Azure ML Studio shows one pipeline job whose graph contains the dataprep, data_split, training, evaluation and register steps, all run on Azure ML compute

### Requirement: Compute stops when idle
The compute used for training SHALL stop or scale down by itself when idle (idle shutdown on a compute instance, or 0 minimum nodes on a cluster), so it does not use credits between runs.

#### Scenario: Idle compute
- **WHEN** no job has run for longer than the idle timeout
- **THEN** the compute is stopped, or has 0 active nodes

### Requirement: Runs are logged to the Azure ML workspace
Training and evaluation steps SHALL log their hyperparameters, metrics (accuracy, precision, recall, F1 and ROC AUC on the test set) and artifacts (confusion matrix image and classification report) to the Azure ML workspace's experiment tracking. Steps SHALL also write progress messages to the job's standard logs.

#### Scenario: Metrics visible after a run
- **WHEN** a pipeline job finishes
- **THEN** the training and evaluation steps in Azure ML Studio show the logged parameters, the five test metrics and the confusion matrix image

#### Scenario: Step logs available
- **WHEN** a step fails
- **THEN** its error and the preceding progress messages can be read in the step's logs in Azure ML Studio

### Requirement: Model artifact includes text processing
The trained model artifact SHALL accept cleaned email text and return a phishing probability. Text vectorisation SHALL be bundled inside the artifact, so no separate preprocessing object is needed at serving time.

#### Scenario: Loading the artifact elsewhere
- **WHEN** the registered model is downloaded and loaded outside Azure
- **THEN** it can score a cleaned email string directly and return a probability between 0 and 1

### Requirement: Evaluation enforces a quality gate inside the pipeline
The evaluation step SHALL pass the model on to registration only if its test F1 is at least `min_f1` (default 0.90) and not more than `tolerance` (default 0.01) below `baseline_f1`, the production model's F1, which is given as a pipeline input. Otherwise the evaluation step SHALL fail.

#### Scenario: Model below threshold
- **WHEN** a new model reaches a test F1 of 0.85 and `min_f1` is 0.90
- **THEN** the evaluation step fails, the register step does not run, and no new model version exists

#### Scenario: First model
- **WHEN** `baseline_f1` is 0 because no model is registered yet, and the new model passes `min_f1`
- **THEN** the gate passes and the register step runs

### Requirement: Passing models are registered with lineage
A model that passes the gate SHALL be registered by the pipeline's register step in the Azure ML model registry, under a fixed model name with an auto-incremented version. After the run, it SHALL be tagged with the git commit SHA, the raw data version, the pipeline job name and its test F1.

#### Scenario: Registration after passing gate
- **WHEN** a model passes the gate after training on data version `2` from commit `abc1234`
- **THEN** the registry shows a new version of `phishing-email-clf` tagged `data_version=2`, `git_sha=abc1234`, the job name and the F1 score

### Requirement: Runtime environments are versioned
The Python environments used by the pipeline steps (one for preprocessing, one for training and evaluation) SHALL be defined in version-controlled files and registered as versioned Azure ML environments. Every component SHALL reference an explicit environment version.

#### Scenario: Dependency change
- **WHEN** a conda file changes and its environment is registered again under a bumped version
- **THEN** a new environment version exists, and older pipeline jobs still show the version they used
