"""Classify research responses without confusing errors with empty results."""

def classify(status, payload=None):

    if status == 429:
        return "rate_limited"

    if status in (401, 403):
        return "access_denied"

    if status in (408, 504):
        return "timeout"

    if 500 <= status <= 599:
        return "server_unavailable"

    if 300 <= status <= 399:
        return "redirect"

    if status != 200:
        return "http_error"

    if not isinstance(payload, dict):
        return "invalid_response"

    if "error" in payload:
        error = payload["error"]

        if not isinstance(error, dict):
            return "api_error"

        code = str(error.get("code", "")).lower()

        if "ratelimit" in code:
            return "rate_limited"

        if "busy" in code or "maxlag" in code:
            return "server_busy"

        return "api_error"

    query = payload.get("query")

    if not isinstance(query, dict):
        return "invalid_response"

    rows = query.get("search")

    if not isinstance(rows, list):
        return "invalid_response"

    if not rows:
        return "no_results"

    return "candidates_found"
