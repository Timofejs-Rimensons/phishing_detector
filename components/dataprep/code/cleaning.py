import html
import re

URL_TOKEN = "urltoken"
EMAIL_TOKEN = "emailtoken"

URL_PATTERN = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
HTML_TAG_PATTERN = re.compile(r"<[^>]*>")
WHITESPACE_PATTERN = re.compile(r"\s+")


def _replace_tag(match: re.Match) -> str:
    links_in_tag = len(URL_PATTERN.findall(match.group(0)))
    return f" {URL_TOKEN} " * links_in_tag or " "


def clean_text(text) -> str:
    """Normalises one email for the model. Used by the dataprep component and by the API."""
    if not isinstance(text, str):
        return ""
    text = html.unescape(text)
    text = HTML_TAG_PATTERN.sub(_replace_tag, text)
    text = URL_PATTERN.sub(f" {URL_TOKEN} ", text)
    text = EMAIL_PATTERN.sub(f" {EMAIL_TOKEN} ", text)
    text = text.lower()
    return WHITESPACE_PATTERN.sub(" ", text).strip()
