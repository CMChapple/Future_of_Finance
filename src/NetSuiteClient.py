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
url = f"https://{options["accountNumber"]}.suitetalk.api.netsuite.com/services/rest/query/v1/suiteql"

def query(query, *, 
          auth=netsuite_authorization, target="items", 
          hasLinks=False, limit=1000, page=0, getAll=True):
    
    headers = {"Content-Type": "application/json", "Prefer": "transient"}
    response = requests.request(
        "POST", f"{url}?limit={limit}&offset={page*limit}", auth=auth, headers=headers, json={"q": query}, timeout=30
    )

    output = response.json()

    result = []

    def addResults(result):
        if (target == 'items' and not hasLinks):
            for i in range(0,len(output[target])):
                output[target][i].pop('links')
            result += output[target]
        elif target == None:
            return output
        else:
            result += output[target]
        return result
    print(output)
    result = addResults(result)
    while output["hasMore"] and getAll:
        page = page + 1
        response = requests.request(
            "POST", f"{url}?limit={limit}&offset={page*limit}", auth=auth, headers=headers, json={"q": query}, timeout=30
        )
        result = addResults(result)
    return result