import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

EXAMPLE_EMAIL = "Your account is locked. Verify your password at http://secure-bank-login.example/verify"


def request_json(url: str, payload: dict | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.status, json.loads(response.read())


def wait_until_healthy(base_url: str, timeout: int) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            status, body = request_json(f"{base_url}/health")
            if status == 200 and body.get("status") == "ok":
                return
        except (urllib.error.URLError, ConnectionError, OSError):
            pass
        time.sleep(2)
    raise RuntimeError(f"{base_url}/health did not return ok within {timeout} seconds")


def check_api(base_url: str, expected_model_version: str | None) -> None:
    _, version = request_json(f"{base_url}/version")
    print("version:", version)
    if expected_model_version and version["model_version"] != expected_model_version:
        raise RuntimeError(f"Expected model version {expected_model_version}, got {version['model_version']}")

    _, prediction = request_json(f"{base_url}/predict", {"email_text": EXAMPLE_EMAIL})
    print("prediction:", prediction)
    if prediction["label"] not in ("phishing", "safe") or not 0 <= prediction["probability_phishing"] <= 1:
        raise RuntimeError(f"Unexpected prediction: {prediction}")


def main():
    """Starts the API image (or uses a running API) and checks /health, /version and /predict."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=str, dest="image", default=None, help="Docker image to start; leave out to test --url")
    parser.add_argument("--url", type=str, dest="url", default="http://localhost:8080", help="Base URL of a running API")
    parser.add_argument("--port", type=int, dest="port", default=18000, help="Host port for the container started from --image")
    parser.add_argument("--timeout", type=int, dest="timeout", default=60, help="Seconds to wait for /health")
    parser.add_argument("--expected_model_version", type=str, dest="expected_model_version", default=None, help="Fail if /version reports another model version")
    args = parser.parse_args()

    container = None
    base_url = args.url
    if args.image:
        container = subprocess.run(
            ["docker", "run", "-d", "-p", f"{args.port}:8000", args.image],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        base_url = f"http://localhost:{args.port}"
        print("started container", container[:12], "from", args.image)

    try:
        wait_until_healthy(base_url, args.timeout)
        check_api(base_url, args.expected_model_version)
        print("SMOKE TEST PASSED")
    except Exception as exc:
        print("SMOKE TEST FAILED:", exc)
        if container:
            subprocess.run(["docker", "logs", container])
        sys.exit(1)
    finally:
        if container:
            subprocess.run(["docker", "rm", "-f", container], capture_output=True)


if __name__ == "__main__":
    main()
