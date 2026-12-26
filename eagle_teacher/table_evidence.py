"""Extract labelled numeric values from simple HTML tables."""

from bs4 import BeautifulSoup
from .research_domains import normalize
from .current_values import parse_value


def table_values(html, *, unit):
    if not isinstance(html, str):
        return []

    if len(html) > 2_000_000:
        return []

    soup = BeautifulSoup(html, "html.parser")
    results = {}

    def add(label, raw):
        label = normalize(label)

        if not label or not any(c.isalpha() for c in label):
            return

        parsed = parse_value(raw)

        if parsed is None:
            parsed = parse_value(f"{raw} {unit}")

        if parsed is None:
            return

        value = parsed["value"]
        actual_unit = parsed["unit"]

        if actual_unit != unit:
            return

        key = (label, value, actual_unit)

        results[key] = {
            "label": label,
            "value": str(value),
            "unit": actual_unit,
        }

    for table in soup.find_all("table")[:100]:
        if table.find("table"):
            continue

        if table.find(attrs={"rowspan": True}):
            continue

        if table.find(attrs={"colspan": True}):
            continue

        rows = []

        for tr in table.find_all("tr")[:200]:
            cells = [
                c.get_text(" ", strip=True)
                for c in tr.find_all(
                    ["td", "th"], recursive=False
                )
            ]

            if cells:
                rows.append(cells)

        # Horizontal table: labels above values.
        if (
            len(rows) == 2
            and len(rows[0]) == len(rows[1])
            and len(rows[0]) >= 2
        ):
            for label, raw in zip(rows[0], rows[1]):
                add(label, raw)

        # Vertical table: label beside value.
        if rows and all(len(row) == 2 for row in rows):
            for label, raw in rows:
                add(label, raw)

    return list(results.values())
