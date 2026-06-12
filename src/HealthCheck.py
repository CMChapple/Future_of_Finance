# import requests
# from requests_oauthlib import OAuth1


# # -----------------------------------------------------------
# # NetSuite TBA Credentials — fill in before running
# # -----------------------------------------------------------
# ACCOUNT_ID       = ""   # e.g. "1234567"  (also used in the base URL)
# CONSUMER_KEY     = ""
# CONSUMER_SECRET  = ""
# TOKEN_ID         = ""
# TOKEN_SECRET     = ""
# # -----------------------------------------------------------

# BASE_URL = f"https://{ACCOUNT_ID}.suitetalk.api.netsuite.com/services/rest"


# def get_auth() -> OAuth1:
#     return OAuth1(
#         client_key=CONSUMER_KEY,
#         client_secret=CONSUMER_SECRET,
#         resource_owner_key=TOKEN_ID,
#         resource_owner_secret=TOKEN_SECRET,
#         signature_method="HMAC-SHA256",
#         realm=ACCOUNT_ID,
#     )


# def connect() -> requests.Session:
#     """Return an authenticated Session ready to call the NetSuite REST API."""
#     session = requests.Session()
#     session.auth = get_auth()
#     session.headers.update({
#         "Content-Type": "application/json",
#         "Prefer": "transient",
#     })

#     # Verify connectivity with a lightweight metadata ping
#     test_url = f"{BASE_URL}/metadata-catalog"
#     response = session.get(test_url)
#     response.raise_for_status()

#     print("NetSuite connection successful.")
#     return session


# if __name__ == "__main__":
#     session = connect()
