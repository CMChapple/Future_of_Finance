# FOR TESTING PURPOSES ONLY, KEYS LEAD TO DUMMY ACCOUNTS AND WILL BE SECURE BY PUBLIC RELEASE

NETSUITE_KEY = {
        "consumerKey": "eca84d775ec2d9d35d419de8173eb2215dfbfe5dee49247fa4c9fc6e02475e26",
        "consumerSecret": "95768dd279dc017e4db4a7da6bc40d2fec1e9a9c473688e98becc92c5e394816",
        "tokenKey": "f44f5f58f40b0e4df5f1b8192bb4d36a4e0aaf5a278d9b0515c20a7fe6072968",
        "tokenSecret": "6d0adab9ba0b2a578c94617749ce9ff702fcdb6151d6bb8eee4794ad4a0b91d8",
        "accountNumber": "TD3094301",
        }   
ANTHROPIC_KEY = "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"

def get_api_key(api):
    if api == "NetSuite":
        return NETSUITE_KEY
    elif api == "Anthropic":
        return ANTHROPIC_KEY