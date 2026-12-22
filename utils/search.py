import re

SEARCH_MAX = 100


def build_search_query(args, fields):
    """
    ?search=abc  ->  Mongo query jo given fields mein case-insensitive dhoondta hai.
    Returns: (query, errors)
    """
    search = (args.get("search") or "").strip()
    if not search:
        return {}, None
    if len(search) > SEARCH_MAX:
        return None, {"search": f"search must be at most {SEARCH_MAX} characters"}
    # re.escape: "(" ya "*" jaise characters regex na banein
    pattern = {"$regex": re.escape(search), "$options": "i"}
    return {"$or": [{field: pattern} for field in fields]}, None