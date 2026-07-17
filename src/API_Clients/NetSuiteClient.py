"""
:author: Christopher Chapple
:credits: Christopher Chapple, Serhii Tymoshenko
:version: 0.26.7.9
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — NetSuiteClient

API handler that sends SQL queries to the SuiteQL API
"""

from requests_oauthlib import OAuth1
import requests
from API_Clients.API_KeyStore import get_api_key as key


class BadOutputException(Exception):
    pass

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

session = requests.Session()
netsuite_authorization = build_netsuite_auth()




def query(prompt: str, *, 
          auth:OAuth1 =netsuite_authorization, target:str="items", 
          hasLinks:bool=False, limit=1000, page=0, getAll=True):
    """
    A query interface for the NetSuite API. Beware of high overhead cost of queries, it is best to leave multiple calls to threads. Size of query has little impact on performance for `n <= 1000`, then max limit takes effect and the overhead is triggered multiple times via recursion.

    :param prompt: An SQL query passed via String. Multiple line strings are supported. Indentation does not impact performance in any way
    
    :param auth: An authorization, defaults to an auth built with hardcoded keys
    
    :param target: Filters into a specific dictionary value from the JSON output. Can be "links": provides https link from the request as well as previous or next links, "count": the total number of results, "hasMore": bool, 'true' if there are more outputs that have been limited, "items" (default) the information requested by the query, "offset": the number of items skipped, and "totalResults": the number of potential results

    :param hasLinks: If False, trims the links dictionary item automatically, useful for isolating requested information with "item" target

    :param limit: The number of outputs that can be presented at once

    :param page: The offset divided by the limit, allows to view a set of items

    :param getAll: When True, ignore limit and collect all results by recursively scanning each page

    :returns: Query output in the form of a list of dictionaries. Single item queries (i.e. query("SELECT COUNT(*) FROM account)) should be handled as query(*)[0].
    :rtype: list[dict]

    :raises: BadOutputException: when json output is an error message, caused by a faulty query
    """
    
    # Key Word storage for recursive calling
    kwargs = {"prompt":prompt ,"auth":auth, "target":target, 
              "hasLinks":hasLinks, "limit":limit, "page": page+1, 
              "getAll":getAll}
    
    headers = {"Content-Type": "application/json", "Prefer": "transient"}      # Request Header
    url = f"https://{options["accountNumber"]}.suitetalk.api.netsuite.com/services/rest/query/v1/suiteql"

    # Sends a json request to the NetSuite servers and receives a json output
    output = session.post(
        f"{url}?limit={limit}&offset={page*limit}",
        auth=auth, headers=headers, json={"q": prompt}, 
        timeout=30
    ).json()

    result = []
    try: # If output is an error message, the code will error triggering the try/catch
        if target == 'items' and not hasLinks:        # If the user requests just the contents of the output...
            for item in range(len(output['items'])):  # For dictionary in the output list
                output['items'][item].pop('links')    # Remove the links keyword
            result += output['items']
        elif target is None:                          # None = entire output, untrimmed
            result += output
        else:                                         # Return requested target
            result += output[target]

        if bool(output["hasMore"]) and getAll:
            result += query(**kwargs)

    except Exception as exc: # If the code does fail then print the exception, prompt, and output for debug
        print(f"NetSuite query failed: {exc}") 
        print_lines = prompt.split("\n")
        for row in range(0,len(print_lines)):
            print(row + 1, print_lines[row])
        # for item in output["o:errorDetails"]:
        #     for itemitem in item:
        #         print(".      " + itemitem, sep="\n\n")
        print(output["o:errorDetails"][0]["detail"].split("]: ")[-1])
        raise BadOutputException()

    return result