"""Track discovery provenance without assigning factual trust."""

from .research_learning import METHODS

class DiscoveryHistory:
    def __init__(self):
        self.origins = {}

    def record(self, url, method):
        if method not in METHODS:
            return False

        from .document_provider import document_group

        if not document_group(url):
            return False

        self.origins.setdefault(url, method)
        return True

    def inherit(self, parent, child):
        method = self.origins.get(parent)

        if method is None:
            return False

        return self.record(child, method)

    def annotate(self, attempt):
        method = self.origins.get(attempt.get("url"))

        if method is not None:
            attempt["discovery_method"] = method

        return attempt
