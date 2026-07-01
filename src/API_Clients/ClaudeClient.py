"""Thin wrapper around the Anthropic (Claude) API.

Centralizes client construction and the default request parameters so the rest
of the app can ask Claude a question without touching the SDK directly. The API
key is pulled from api_key_store rather than hardcoded.
"""

import anthropic
from API_Clients import API_KeyStore

# Selectable models and thinking modes, indexed from 0 (lightest) upward, so a
# caller scales capability with a single integer rather than a magic string.
MODELS = ["claude-haiku-4-5", "claude-sonnet-4-6", "claude-opus-4-8"]
THINKING_TYPES = ["disabled", "enabled", "adaptive"]

# Defaults as indices into the lists above. Sonnet with thinking off is the
# app default: fast, and capable enough for the report's narrative section.
DEFAULT_MODEL = 1       # claude-sonnet-4-6
DEFAULT_THINKING = 0    # disabled

# Modest cap — the insights section is only a few short paragraphs.
DEFAULT_MAX_TOKENS = 500


class MissingAPIKeyError(Exception):
    """Raised when no API key is configured anywhere."""


def _build_client():
    """Construct an Anthropic client using the stored key."""
    api_key = API_KeyStore.get_api_key("Anthropic")
    if not api_key:
        raise MissingAPIKeyError(
            "No Anthropic API key found. Open Settings to add one."
        )
    return anthropic.Anthropic(api_key=api_key)


def test_connection():
    """Make a tiny request to confirm the stored key authenticates.

    Returns (ok, message). `ok` is False on auth failure or any API error, with
    a human-readable message suitable for showing in the GUI.
    """
    try:
        client = _build_client()
        client.messages.create(
            model=MODELS[DEFAULT_MODEL],
            max_tokens=8,
            messages=[{"role": "user", "content": "ping"}],
        )
        return True, "Connection successful."
    except MissingAPIKeyError as exc:
        return False, str(exc)
    except anthropic.AuthenticationError:
        return False, "Authentication failed — the API key is invalid."
    except anthropic.APIConnectionError:
        return False, "Could not reach the Claude API. Check your connection."
    except anthropic.APIStatusError as exc:
        return False, f"API error ({exc.status_code}): {exc.message}"


def ask(prompt, *, system=None, modelLevel=DEFAULT_MODEL, max_tokens=DEFAULT_MAX_TOKENS, thinkingLevel=DEFAULT_THINKING):
    """Send a single prompt to Claude and return the response text.

    Streams the response (recommended for long outputs) and returns the full
    concatenated text once complete. Raises MissingAPIKeyError if unconfigured;
    lets anthropic.* exceptions propagate so callers can handle them.
    """
    client = _build_client()

    kwargs = {
        "model": MODELS[modelLevel],
        "max_tokens": max_tokens,
        "thinking": {"type": THINKING_TYPES[thinkingLevel]},
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    parts = []
    with client.messages.stream(**kwargs) as stream:
        for text in stream.text_stream:
            parts.append(text)
    return "".join(parts)
