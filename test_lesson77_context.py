from eagle_teacher.contextual_evidence import (
    paragraphs, adjacent_pairs
)

def test_same_paragraph():
    html = """
    <article>
    <p>Glaciers exist in mountains.
    They are melting rapidly.</p>
    </article>
    """

    assert list(adjacent_pairs(html)) == [
        ("Glaciers exist in mountains.",
         "They are melting rapidly.")
    ]


def test_separate_paragraphs():
    html = """
    <p>Glaciers exist in mountains.</p>
    <p>They are melting rapidly.</p>
    """

    assert list(adjacent_pairs(html)) == []


def test_heading_not_antecedent():
    html = """
    <h2>Glaciers exist in mountains.</h2>
    <p>They are melting rapidly.</p>
    """

    assert list(adjacent_pairs(html)) == []


def test_navigation_excluded():
    html = """
    <nav><p>Objects are visible.
    They may disappear.</p></nav>
    <article><p>Plants exist here.</p></article>
    """

    assert list(adjacent_pairs(html)) == []


def test_original_order():
    html = """
    <p>Plants exist here.
    They are growing.
    Their leaves are green.</p>
    """

    assert paragraphs(html) == [
        ("Plants exist here.",
         "They are growing.",
         "Their leaves are green.")
    ]


def test_no_skipping_short_sentence():
    html = """
    <p>Glaciers exist in mountains.
    Stop.
    They are melting rapidly.</p>
    """

    assert list(adjacent_pairs(html)) == []


def test_no_skipping_long_sentence():
    html = (
        "<p>Glaciers exist in mountains. "
        + "Other objects " + "remain " * 100
        + ". They are melting rapidly.</p>"
    )

    assert list(adjacent_pairs(html)) == []


def test_script_excluded():
    html = """
    <script>
    <p>Plants exist here. They are growing.</p>
    </script>
    """

    assert list(adjacent_pairs(html)) == []


def test_invalid_input():
    assert paragraphs(None) == []
    assert paragraphs(123) == []


def test_paragraph_budget():
    html = "<p>Plants exist here.</p>" * 1100

    assert len(paragraphs(html)) == 1000


def test_inline_markup():
    html = """
    <p>Glaciers exist in <b>mountains</b>.
    They are melting rapidly.</p>
    """

    assert list(adjacent_pairs(html)) == [
        ("Glaciers exist in mountains.",
         "They are melting rapidly.")
    ]
