from eagle_teacher.table_evidence import table_values


def test_vertical():
    html = """
    <table>
    <tr><td>Net ücret</td><td>18.750,50</td></tr>
    <tr><td>Brüt ücret</td><td>22.000,00</td></tr>
    </table>
    """

    rows = table_values(html, unit="TRY")
    values = {r["label"]: r["value"] for r in rows}

    assert values["net ucret"] == "18750.50"
    assert values["brut ucret"] == "22000.00"


def test_horizontal():
    html = """
    <table>
    <tr><th>Net ücret</th><th>Brüt ücret</th></tr>
    <tr><td>12500</td><td>15000</td></tr>
    </table>
    """

    rows = table_values(html, unit="TRY")
    values = {r["label"]: r["value"] for r in rows}

    assert values == {
        "net ucret": "12500",
        "brut ucret": "15000",
    }


def test_duplicate():
    html = """
    <table>
    <tr><td>Net ücret</td><td>20000</td></tr>
    </table>
    """

    assert len(table_values(html * 2, unit="TRY")) == 1


def test_wrong_unit():
    html = """
    <table>
    <tr><td>Kesinti oranı</td><td>%14</td></tr>
    </table>
    """

    assert table_values(html, unit="TRY") == []


def test_percentage():
    html = """
    <table>
    <tr><td>Yıllık değişim</td><td>%12,5</td></tr>
    </table>
    """

    rows = table_values(html, unit="percent")

    assert len(rows) == 1
    assert rows[0]["value"] == "12.5"


def test_invalid_number():
    html = """
    <table>
    <tr><td>Net ücret</td><td>Bilinmiyor</td></tr>
    </table>
    """

    assert table_values(html, unit="TRY") == []


def test_empty():
    assert table_values("", unit="TRY") == []


def test_merged_cells():
    html = """
    <table>
    <tr><td colspan="2">Ücret bilgileri</td></tr>
    <tr><td>Net ücret</td><td>20000</td></tr>
    </table>
    """

    assert table_values(html, unit="TRY") == []
