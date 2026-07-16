import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ALIAS_PATH = os.path.join(os.path.dirname(SCRIPT_DIR), "setup", "alias.txt")

alias = {}

with open(ALIAS_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if not line.startswith('#') and not line.startswith("\n"):
            name, identity = line.rstrip("\n").split("=", 1)
            alias[name] = identity
        else:
            continue

ALIAS_PATH = os.path.join(os.path.dirname(SCRIPT_DIR), "setup", "generalSettings.txt")
settings = {}

with open(ALIAS_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if not line.startswith('#') and not line.startswith("\n"):
            name, identity = line.rstrip("\n").split("=", 1)
            settings[name] = identity
        else:
            continue

# ALIAS_PATH = os.path.join(os.path.dirname(SCRIPT_DIR), "setup", "apiSettings.txt")

# api_settings = {}
# with open(ALIAS_PATH, "r", encoding="utf-8") as f:
#     for line in f:
#         if line[0] != "#":
#             name, identity = line.rstrip("\n").split("=", 1)
#             api_settings[name] = identity
#         else:
#             continue