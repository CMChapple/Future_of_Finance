"""
A Keyring access point to get previously stored API keys

NOTE: All tokens and keys used before this implamentation (for the test accounts) have been destroyed and/or deactivated
"""

import json
import keyring

SERVICE = "FutureOfFinance"


class MissingAPIKeyError(Exception):
    """Raised when a requested credential isn't in the keychain."""


def get_api_key(api):
    secret = keyring.get_password(SERVICE, api)
    if secret is None:
        raise MissingAPIKeyError(
            f"No '{api}' credential found in the keychain. Run the setup step to add it."
        )
    if api == "NetSuite":
        return json.loads(secret)
    return secret