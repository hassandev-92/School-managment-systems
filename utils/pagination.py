def get_pagination(args, default_limit=10, max_limit=50):
    """Read ?page and ?limit from the URL. Returns (page, limit, errors)."""
    errors = {}

    try:
        page = int(args.get("page", 1))
        if page < 1:
            raise ValueError
    except ValueError:
        errors["page"] = "Page must be a positive whole number"
        page = 1

    try:
        limit = int(args.get("limit", default_limit))
        if limit < 1:
            raise ValueError
    except ValueError:
        errors["limit"] = "Limit must be a positive whole number"
        limit = default_limit

    limit = min(limit, max_limit)  # Do not allow huge pages
    return page, limit, errors


def pagination_info(total, page, limit):
    """The extra fields every paginated response carries."""
    pages = (total + limit - 1) // limit  # Round up
    return {"total": total, "page": page, "limit": limit, "pages": pages}