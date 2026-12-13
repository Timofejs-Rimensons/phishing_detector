from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

MAX_EMAIL_LENGTH = 100_000
MAX_BATCH_SIZE = 100

PHISHING_EXAMPLE = (
    "Dear customer, your account has been locked. "
    "Verify your password within 24 hours at http://secure-bank-login.example/verify"
)
SAFE_EXAMPLE = "Hi team, the sprint review moves to Thursday 14:00. The agenda is in the shared folder. Anna"


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("email text must not be empty")
    return value


EmailText = Annotated[str, Field(min_length=1, max_length=MAX_EMAIL_LENGTH), AfterValidator(_not_blank)]


class PredictRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"email_text": PHISHING_EXAMPLE}]})

    email_text: EmailText


class BatchPredictRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"emails": [PHISHING_EXAMPLE, SAFE_EXAMPLE]}]})

    emails: list[EmailText] = Field(min_length=1, max_length=MAX_BATCH_SIZE)


class Prediction(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    label: Literal["phishing", "safe"]
    probability_phishing: float = Field(ge=0.0, le=1.0)
    model_version: str


class BatchPredictResponse(BaseModel):
    predictions: list[Prediction]


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    detail: str | None = None


class VersionResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    api_version: str
    model_name: str
    model_version: str
    data_version: str
    git_sha: str
