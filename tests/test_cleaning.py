import pytest

from cleaning import clean_text


def test_url_is_replaced():
    assert clean_text("Click http://evil.example/login now") == "click urltoken now"


def test_www_url_is_replaced():
    assert clean_text("Visit www.example.com today") == "visit urltoken today"


def test_link_inside_tag_keeps_url_token():
    html_email = '<a href="http://evil.example/login">Verify account</a>'
    assert clean_text(html_email) == "urltoken verify account"


def test_html_tags_and_entities_are_removed():
    assert clean_text("<p>Hello <b>World</b></p>") == "hello world"
    assert clean_text("Tom &amp; Jerry") == "tom & jerry"


def test_email_address_is_replaced():
    assert clean_text("Contact support@bank-secure.com now") == "contact emailtoken now"


def test_case_and_whitespace_are_normalised():
    assert clean_text("  Hello \n\t WORLD  ") == "hello world"


def test_markup_only_becomes_empty():
    assert clean_text("<br>   <hr/>") == ""


@pytest.mark.parametrize("value", [None, float("nan"), 42])
def test_non_string_input_becomes_empty(value):
    assert clean_text(value) == ""


@pytest.mark.parametrize(
    "text",
    [
        "Click http://evil.example/login now",
        '<a href="https://x.example">Reset</a> your PASSWORD at admin@x.example',
        "Plain text with   spaces",
    ],
)
def test_cleaning_is_idempotent(text):
    once = clean_text(text)
    assert clean_text(once) == once
