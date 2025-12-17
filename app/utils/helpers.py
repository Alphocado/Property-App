import json as json_module

def photos_to_list(photos_json):
    """Convert photos JSON string to list"""
    if not photos_json:
        return []
    try:
        return json_module.loads(photos_json)
    except:
        return []

def list_to_photos(photos_list):
    """Convert photos list to JSON string"""
    return json_module.dumps(photos_list)