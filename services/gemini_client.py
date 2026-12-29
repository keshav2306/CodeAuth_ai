import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TIMEOUT_MS = 25000
MAX_RETRY_ATTEMPTS = 2
MAX_PROMPT_CODE_CHARS = 30000

load_dotenv()


def get_model_name():
    """Return the configured Gemini model name."""
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_timeout_ms():
    """Return request timeout in milliseconds (bounded for responsive UI)."""
    raw = os.getenv("GEMINI_TIMEOUT_MS", str(DEFAULT_TIMEOUT_MS))
    try:
        value = int(raw)
        return max(5000, min(60000, value))
    except ValueError:
        return DEFAULT_TIMEOUT_MS


def get_client(timeout_ms=None):
    """Create a configured google-genai client with safe timeout and retry settings."""
    load_dotenv(override=False)
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY not found in .env file. "
            "Add your key to .env to enable Gemini AI insights."
        )

    retry_options = types.HttpRetryOptions(
        initial_delay=1.0,
        attempts=MAX_RETRY_ATTEMPTS,
        exp_base=2.0,
        max_delay=5.0,
        jitter=0.5,
        http_status_codes=[
            429,
            500,
            502,
            503,
        ],
    )

    http_options = types.HttpOptions(
        retry_options=retry_options,
        timeout=timeout_ms if timeout_ms is not None else get_timeout_ms(),
    )

    return genai.Client(
        api_key=api_key,
        http_options=http_options,
    )


def truncate_code_for_prompt(code, max_chars=MAX_PROMPT_CODE_CHARS):
    """Truncate very large files before sending to Gemini while noting truncation."""
    if len(code) <= max_chars:
        return code, False

    truncated = (
        code[:max_chars]
        + "\n\n# ... [Code truncated for Gemini analysis due to file size; "
        "static AST analysis covers the entire file.] ..."
    )
    return truncated, True


def generate_response(prompt, json_mode=False, timeout_ms=None):
    """Call Gemini generate_content with timeout protection and optional JSON mode."""
    client = get_client(timeout_ms=timeout_ms)
    model_name = get_model_name()

    config = None
    if json_mode:
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        )

    kwargs = {
        "model": model_name,
        "contents": prompt,
    }
    if config is not None:
        kwargs["config"] = config

    response = client.models.generate_content(**kwargs)

    text = getattr(response, "text", None)
    if not text or not text.strip():
        raise ValueError(
            f"Empty response received from Gemini model '{model_name}'."
        )

    return text


def test_gemini_connection():
    """Verify live connectivity to the configured Gemini model."""
    return generate_response(
        "Reply with exactly: CodeAuth AI Connected Successfully"
    )
