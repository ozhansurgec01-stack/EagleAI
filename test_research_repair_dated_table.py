from eagle_teacher.dated_table_evidence import (
    dated_table_values,
)


def read(html):
    return dated_table_values(
        html, unit="TRY", as_of="2026-12-24"
    )


def table(period, value):
    return f"""
    <table>
      <caption>{period}</caption>
      <tr><td>Net ücret</td><td>{value}</td></tr>
    </table>
    """


def test_current_and_future():
    rows = read(
        table("01/01/2026 - 31/12/2026", "25000")
        + table("01/01/2027 - 31/12/2027", "35000")
    )

    assert len(rows) == 2

    assert {
        r["value"]: r["period_status"] for r in rows
    } == {
        "25000": "within_period",
        "35000": "future",
    }


def test_expired():
    rows = read(
        table("01/01/2024 - 31/12/2024", "17000")
    )

    assert rows[0]["period_status"] == "expired"


def test_heading():
    html = """
    <h3>01/01/2026 - 31/12/2026</h3>
    <table>
      <tr><td>Net ücret</td><td>27000</td></tr>
    </table>
    """

    rows = read(html)

    assert len(rows) == 1
    assert rows[0]["value"] == "27000"


def test_missing_date():
    assert read(table("Ücret bilgisi", "27000")) == []


def test_ambiguous_date():
    assert read(table(
        "01/01/2026 - 31/12/2026 "
        "01/01/2027 - 31/12/2027",
        "27000",
    )) == []


def test_duplicate():
    html = table(
        "01/01/2026 - 31/12/2026", "27000"
    )

    assert len(read(html * 2)) == 1


def test_unrelated_heading():
    html = """
    <h3>01/01/2026 - 31/12/2026</h3>
    <p>Başka bir konu</p>
    <table>
      <tr><td>Net ücret</td><td>27000</td></tr>
    </table>
    """

    assert read(html) == []


def test_same_value_different_periods():
    rows = read(
        table("01/01/2025 - 31/12/2025", "25000")
        + table("01/01/2026 - 31/12/2026", "25000")
    )

    assert len(rows) == 2
