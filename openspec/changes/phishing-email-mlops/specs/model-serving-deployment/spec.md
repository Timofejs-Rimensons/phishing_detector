# Spec Delta

## Purpose

Packages the prediction API and a specific model version into a versioned container image, and runs it reliably on a local Kubernetes cluster with health checks, scaling, rolling updates and rollback.

## ADDED Requirements

### Requirement: API image bundles a fixed model version
The API SHALL be packaged as a Docker image that contains exactly one registered model version. The model SHALL be downloaded at build time, not at container start, so a given image always serves the same model.

#### Scenario: Running the image offline
- **WHEN** the image is started without network access to Azure
- **THEN** the API starts, `GET /health` returns `200`, and `GET /version` reports the bundled model version

### Requirement: Images are semantically versioned
Each image SHALL be tagged `<api_version>-m<model_version>` (for example `1.2.0-m3`) and pushed to a container registry. The tag `latest` SHALL NOT be used for deployments. The API version SHALL come from a version-controlled file in the repository.

#### Scenario: New model, same API code
- **WHEN** model version `4` is built with API version `1.2.0`
- **THEN** an image tagged `1.2.0-m4` is pushed, and image `1.2.0-m3` is still available in the registry

### Requirement: Image tags are immutable
A build SHALL NOT overwrite an image tag that already exists in the registry. If API code changed without an API version bump, and the resulting tag already exists, the build SHALL fail with a message asking for a version bump.

#### Scenario: API change without version bump
- **WHEN** API code changes, `VERSION` stays `1.2.0`, and image `1.2.0-m3` already exists
- **THEN** the build fails, nothing is pushed, and the error says to bump the API version

### Requirement: Image runs as a non-root user
The image SHALL run the API process as a non-root user and expose a single HTTP port.

#### Scenario: Process user
- **WHEN** the container is inspected while running
- **THEN** the API process is not running as UID 0

### Requirement: Kubernetes deployment with health probes
The API SHALL run on the local Kubernetes cluster (Docker Desktop) in a dedicated namespace. It SHALL run as a Deployment with at least 2 replicas, readiness and liveness probes on `/health`, and CPU and memory requests and limits.

#### Scenario: Unhealthy pod
- **WHEN** a pod's `/health` starts returning `503`
- **THEN** Kubernetes removes the pod from the Service endpoints and restarts it after the liveness probe fails

### Requirement: Service reachable from the host
The deployment SHALL be exposed through a Kubernetes Service, so the API is reachable from the host machine at a fixed local address and port.

#### Scenario: Calling the cluster from the host
- **WHEN** a user sends `POST /predict` to the documented local address
- **THEN** a prediction is returned by one of the pods

### Requirement: Zero-downtime rolling updates
Updating the deployment to a new image SHALL use a rolling update that keeps at least one ready pod serving at all times.

#### Scenario: Update under traffic
- **WHEN** the image is changed from `1.2.0-m3` to `1.2.0-m4` while requests are being sent
- **THEN** every request gets a successful response, and afterwards `GET /version` reports model version `4`

### Requirement: Failed rollout is rolled back
When a new image does not become ready within the rollout timeout, the deployment SHALL be rolled back to the previous working revision.

#### Scenario: Broken image
- **WHEN** a new image fails its readiness probe during rollout
- **THEN** the deployment is rolled back and `GET /version` reports the previous version

### Requirement: Horizontal autoscaling
The deployment SHALL have a HorizontalPodAutoscaler that scales between 2 and 5 replicas based on CPU usage.

#### Scenario: Load increase
- **WHEN** average CPU usage stays above the target utilisation under load
- **THEN** the replica count increases, but not above 5

### Requirement: Runtime configuration is external
The decision threshold and log level SHALL be set through Kubernetes configuration (a ConfigMap passed as environment variables), not baked into the image.

#### Scenario: Changing the threshold
- **WHEN** the threshold in the ConfigMap is changed and the pods are restarted
- **THEN** predictions use the new threshold, and the image tag is unchanged
