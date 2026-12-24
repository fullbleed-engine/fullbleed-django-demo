"""Minimal settings for the standalone wheel tests."""

SECRET_KEY = "test-only"
DEFAULT_CHARSET = "utf-8"
USE_TZ = True
ROOT_URLCONF = "tests.test_responses"
TEMPLATES = []
