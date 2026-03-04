import json

def load_json_dict(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
