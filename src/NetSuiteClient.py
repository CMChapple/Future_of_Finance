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

print("Building Session...")
session = requests.Session()
netsuite_authorization = build_netsuite_auth()


url = f"https://{options["accountNumber"]}.suitetalk.api.netsuite.com/services/rest/query/v1/suiteql"

def query(prompt: str, *, 
          auth:OAuth1 =netsuite_authorization, target:str="items", 
          hasLinks:bool=False, limit=1000, page=0, getAll=True):
    """
    A query interface for the NetSuite API.

    :param query: An SQL query passed via String. Multiple line strings are supported. Indentation does not impact performance in any way
    
    :param auth: An authorization, defaults to an auth built with hardcoded keys
    
    :param target: Filters into a specific dictionary value from the JSON output. Can be "links": provides https link from the request as well as previous or next links, "count": the total number of results, "hasMore": bool, 'true' if there are more outputs that have been limited, "items" (default) the information requested by the query, "offset": the number of items skipped, and "totalResults": the number of potential results

    :param hasLinks: If False, trims the links dictionary item automatically, useful for isolating requested information with "item" target

    :param limit: The number of outputs that can be presented at once

    :param page: The offset divided by the limit, allows to view a set of items

    :param getAll: When True, ignore limit and collect all results by recursively scanning each page
    """
    
    # Key Word storage for recursive calling
    kwargs = {"prompt":prompt ,"auth":auth, "target":target, "hasLinks":hasLinks, "limit":limit, "page": page+1, "getAll":getAll}

    headers = {"Content-Type": "application/json", "Prefer": "transient"}

    if session:
        output = session.post(
            f"{url}?limit={limit}&offset={page*limit}", auth=auth, headers=headers, json={"q": prompt}, timeout=30
        ).json()
    else:
        print("##### SESSION FAILED #####")
        output = requests.request(
            "POST", f"{url}?limit={limit}&offset={page*limit}", auth=auth, headers=headers, json={"q": prompt}, timeout=30
        ).json()

    result = []
    try:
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
    except:
        print(output)

    return result