"""Research strategy learning, never factual verification."""

from math import sqrt, log

METHODS = (
    "educational",
    "academic",
    "institutional",
    "general",
    "publisher_links",
)

OUTCOMES = {
    "verified_evidence": 1.0,
    "partial_evidence": 0.35,
    "no_direct_evidence": 0.0,
    "no_candidates": 0.0,
    "unavailable": 0.0,
}

class ResearchLearning:
    def __init__(self):
        self.stats = {}

    def context(self, request):
        from .research_domains import classify_domains

        domains = classify_domains(
            request.alternate_label
            or request.label
            or request.subject
        )

        return (
            request.kind,
            domains[0] if domains else "general"
        )

    def observe(self, request, method, outcome,
                *, validated=False):

        if validated is not True:
            raise ValueError("Unvalidated observation")

        if method not in METHODS:
            raise ValueError("Unknown method")

        if outcome not in OUTCOMES:
            raise ValueError("Unknown outcome")

        context = self.context(request)

        for key in {
            context,
            (context[0], "*"),
            ("*", "*")
        }:
            methods = self.stats.setdefault(key, {})
            row = methods.setdefault(
                method, [0, 0.0]
            )

            row[0] += 1
            row[1] += OUTCOMES[outcome]

    def rank(self, request, *, tried=()):
        context = self.context(request)

        prior = {
            "mechanism": (
                "educational", "institutional",
                "general", "academic",
                "publisher_links"
            ),
            "possibility": (
                "institutional", "academic",
                "educational", "general",
                "publisher_links"
            ),
        }.get(request.kind, METHODS)

        local = self.stats.get(context, {})
        shared = self.stats.get(
            (context[0], "*"), {}
        )

        total = sum(
            row[0] for row in local.values()
        )

        def score(method):
            n, reward = local.get(
                method, [0, 0.0]
            )

            sn, sr = shared.get(
                method, [0, 0.0]
            )

            base = (sr+1)/(sn+2)
            estimate = (reward+2*base)/(n+2)

            exploration = min(
                0.15,
                0.20*sqrt(
                    log(total+2)/(n+1)
                )
            )

            return (
                estimate+exploration,
                -prior.index(method)
            )

        return sorted(
            (m for m in METHODS if m not in tried),
            key=score,
            reverse=True
        )

    def save(self, path):
        import json
        import os
        import tempfile
        from pathlib import Path

        path = Path(path)
        path.parent.mkdir(
            parents=True, exist_ok=True
        )

        payload = {
            "version": 1,
            "records": [
                {
                    "kind": kind,
                    "domain": domain,
                    "methods": methods
                }
                for (kind, domain), methods
                in sorted(self.stats.items())
            ]
        }

        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                delete=False
            ) as f:
                temporary = f.name
                json.dump(
                    payload, f,
                    allow_nan=False
                )
                f.flush()
                os.fsync(f.fileno())

            os.replace(temporary, path)

        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    @classmethod
    def load(cls, path):
        import json
        from pathlib import Path
        from math import isfinite

        path = Path(path)
        learner = cls()

        if not path.exists():
            return learner

        if path.stat().st_size > 262144:
            raise ValueError("Memory size limit")

        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if (
            not isinstance(data, dict)
            or data.get("version") != 1
            or not isinstance(data.get("records"), list)
            or len(data["records"]) > 512
        ):
            raise ValueError("Invalid memory format")

        restored = {}

        for record in data["records"]:
            if not isinstance(record, dict):
                raise ValueError("Invalid record")

            kind = record.get("kind")
            domain = record.get("domain")
            methods = record.get("methods")

            if not all(
                isinstance(x, str) and 0 < len(x) <= 64
                for x in (kind, domain)
            ):
                raise ValueError("Invalid context")

            key = (kind, domain)

            if key in restored:
                raise ValueError("Duplicate context")

            if not isinstance(methods, dict):
                raise ValueError("Invalid methods")

            checked = {}

            for method, row in methods.items():
                if (
                    method not in METHODS
                    or not isinstance(row, list)
                    or len(row) != 2
                ):
                    raise ValueError("Invalid method")

                n, reward = row

                if (
                    type(n) is not int
                    or not 1 <= n <= 1000000000
                    or type(reward) not in (int, float)
                    or not 0 <= reward <= n
                    or not isfinite(reward)
                ):
                    raise ValueError("Invalid score")

                checked[method] = [n, reward]

            restored[key] = checked

        learner.stats = restored
        return learner
