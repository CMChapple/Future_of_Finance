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

def query(prompt, *, 
          auth=netsuite_authorization, target="items", 
          hasLinks=False, limit=1000, page=0, getAll=True):
    
    kwargs = {"prompt":prompt ,"auth":auth, "target":target, "hasLinks":hasLinks, "limit":limit, "page": page+1, "getAll":getAll}

    headers = {"Content-Type": "application/json", "Prefer": "transient"}
    output = requests.request(
        "POST", f"{url}?limit={limit}&offset={page*limit}", auth=auth, headers=headers, json={"q": prompt}, timeout=30
    ).json()
    print(len(output["items"]))

    result = []

    if (target == 'items' and not hasLinks):
        for i in range(0,len(output[target])):
            output[target][i].pop('links')
        result += output[target]
    elif target == None:
        result += output
    else:
        result += output[target]

    if bool(output["hasMore"]) and getAll:
        print(f"query {page} done")
        result += query(**kwargs)

    return result