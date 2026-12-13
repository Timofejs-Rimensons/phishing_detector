# Spec Delta

## Purpose

Turns the raw Kaggle phishing email dataset into clean, labelled, versioned training data stored in the Azure ML workspace, so every model can be traced back to the exact data it was trained on.

## ADDED Requirements

### Requirement: Raw dataset is stored as a versioned cloud data asset
The raw Kaggle *Phishing Email Detection* CSV SHALL be uploaded to the Azure ML workspace's storage and registered as a named data asset with an explicit version. Raw data files SHALL NOT be committed to the git repository.

#### Scenario: Initial raw upload
- **WHEN** the initial data batch is registered
- **THEN** a raw email data asset with version `1` exists in the Azure ML workspace and is visible in Azure ML Studio under Data

#### Scenario: Raw data kept out of git
- **WHEN** the repository is inspected
- **THEN** no raw or transformed dataset files are tracked, and the data folder is listed in `.gitignore`

### Requirement: Labels are mapped to a binary target
Data preparation SHALL map the label `Phishing Email` to `1` and `Safe Email` to `0`. Rows with any other or missing label SHALL be dropped.

#### Scenario: Known labels
- **WHEN** a row has label `Phishing Email`
- **THEN** its target value is `1`

#### Scenario: Unknown label
- **WHEN** a row has an empty or unrecognised label
- **THEN** the row is excluded from the transformed dataset and counted in the dropped-row statistics

### Requirement: Email text is cleaned consistently
Data preparation SHALL normalise each email's text: lowercase it, strip HTML tags, replace URLs and email addresses with placeholder tokens, and collapse whitespace. The same cleaning SHALL be applied to text received by the prediction API.

#### Scenario: URL replacement
- **WHEN** an email contains `Click http://evil.example/login now`
- **THEN** the cleaned text contains a URL placeholder token instead of the address

#### Scenario: Training and serving parity
- **WHEN** the same raw email text is cleaned during data preparation and in the API
- **THEN** both produce identical cleaned text

### Requirement: Empty and duplicate emails are removed
Data preparation SHALL drop rows whose cleaned text is empty, and SHALL drop exact duplicate cleaned texts, keeping the first occurrence.

#### Scenario: Duplicate rows
- **WHEN** two rows have the same cleaned text
- **THEN** only one of them appears in the transformed dataset

### Requirement: Transformed data is stored as a versioned cloud data asset
The cleaned, labelled dataset SHALL be written to Azure storage and registered as a separate data asset. Its version SHALL match the raw data version it was produced from.

#### Scenario: Transformed asset after pipeline run
- **WHEN** the data preparation step finishes for raw data version `N`
- **THEN** a transformed email data asset version `N` exists in the workspace, containing only the cleaned text and binary target columns

### Requirement: Data is split reproducibly and stratified
The transformed data SHALL be split into training and test sets using a configurable test percentage (default 20) and a fixed random seed. Both sets SHALL keep the class ratio of the full dataset.

#### Scenario: Re-running the split
- **WHEN** the split runs twice on the same data version with the same seed
- **THEN** both runs produce identical training and test sets

#### Scenario: Class balance preserved
- **WHEN** the split finishes
- **THEN** the phishing ratio in the training and test sets each differs from the full dataset's ratio by less than one percentage point

### Requirement: Newer data can be added as a new version
The project SHALL include a way to append a new batch of labelled emails to the existing raw data and register the combined data as the next data asset version. For the demonstration, the original dataset SHALL be split into an initial batch (version 1) and a held-back batch that is added later (version 2).

#### Scenario: Adding the held-back batch
- **WHEN** the held-back batch is appended and registered
- **THEN** raw data version `2` exists, contains every row of version `1` plus the new batch, and version `1` is unchanged

### Requirement: Data preparation reports statistics
Each data preparation run SHALL log the row counts before and after cleaning, the number of dropped rows by reason, and the class distribution, so they are visible for that run in the Azure ML workspace.

#### Scenario: Statistics visible in the workspace
- **WHEN** a data preparation run finishes
- **THEN** its run page in Azure ML Studio shows input rows, output rows, dropped rows and the phishing ratio
