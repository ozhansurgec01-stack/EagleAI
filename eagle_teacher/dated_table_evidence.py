"""Associate explicitly dated tables with their values."""

from bs4 import BeautifulSoup

from .table_period import extract_period, period_status
from .table_evidence import table_values


def dated_table_values(html, *, unit, as_of):
    if not isinstance(html, str) or len(html) > 2_000_000:
        return []

    soup = BeautifulSoup(html, "html.parser")
    results = {}

    for table in soup.find_all("table")[:100]:
        if table.find("table") or table.find_parent("table"):
            continue

        # Accept dates explicitly attached to the table.
        caption = table.find("caption", recursive=False)

        if caption is not None:
            context = caption.get_text(" ", strip=True)
        else:
            previous = table.find_previous_sibling()

            if previous is None:
                continue

            if previous.name not in (
                "h2", "h3", "h4", "h5", "h6"
            ):
                continue

            context = previous.get_text(" ", strip=True)

        period = extract_period(context)

        if period is None:
            continue

        start, end = period

        status = period_status(context, as_of=as_of)

        if status == "unconfirmed":
            continue

        for row in table_values(str(table), unit=unit):
            record = {
                **row,
                "effective_from": start,
                "effective_until": end,
                "period_status": status,
            }

            key = (
                row["label"],
                row["value"],
                row["unit"],
                start,
                end,
            )

            results[key] = record

    return list(results.values())
