from requests_oauthlib import OAuth1
import requests
from API_KeyStore import get_api_key as key

# Stored in plain text TODO fix later

options = key("NetSuite")

def build_netsuite_auth(options=options):
    return OAuth1(
        client_key=options["consumerKey"],
        client_secret=options["consumerSecret"],
        resource_owner_key=options["tokenKey"],
        resource_owner_secret=options["tokenSecret"],
        realm=options["accountNumber"],
        signature_method="HMAC-SHA256",
    )

netsuite_authorization = build_netsuite_auth(options)
netsuite_suiteql_api_endpoint = "https://td3094301.suitetalk.api.netsuite.com/services/rest/query/v1/suiteql"

def querey(querey, auth=netsuite_authorization, target="items", hasLinks=False):
    headers = {"Content-Type": "application/json", "Prefer": "transient"}
    response = requests.request(
        "POST", netsuite_suiteql_api_endpoint, auth=auth, headers=headers, json={"q": querey}, timeout=30
    )

    output = response.json()

    if target == None:
         return output

    if (target == 'items' and not hasLinks):
        for i in range(0,len(output[target])):
            output[target][i].pop('links')
            
    return output[target]