import pytest
from eagle_teacher.html_encoding import decode_html

TEXT = "Türkiye'de ücret, çalışma ve işçi hakları"

@pytest.mark.parametrize("encoding", [
    "utf-8",
    "windows-1254",
    "iso-8859-9",
])
def test_declared_encoding(encoding):
    assert decode_html(
        TEXT.encode(encoding), encoding
    ) == TEXT

@pytest.mark.parametrize("encoding", [
    "windows-1254",
    "iso-8859-9",
    "utf-8",
])
def test_meta_encoding(encoding):
    html = f'<meta charset="{encoding}"><p>{TEXT}</p>'
    assert decode_html(html.encode(encoding)) == html

def test_http_equiv():
    html = (
        '<meta http-equiv="Content-Type" '
        'content="text/html; charset=windows-1254">'
        + TEXT
    )
    assert decode_html(html.encode("cp1254")) == html

def test_utf8_without_header():
    assert decode_html(TEXT.encode("utf-8")) == TEXT

def test_wrong_utf8_header():
    html = '<meta charset="windows-1254">' + TEXT
    assert decode_html(
        html.encode("cp1254"), "utf-8"
    ) == html

def test_utf8_bom():
    assert decode_html(TEXT.encode("utf-8-sig")) == TEXT

def test_utf16_bom():
    assert decode_html(TEXT.encode("utf-16")) == TEXT

def test_unknown_charset():
    assert decode_html(
        TEXT.encode("utf-8"), "invalid-charset"
    ) == TEXT

def test_unknown_legacy_encoding():
    assert decode_html(TEXT.encode("cp1254")) == ""

def test_invalid_input():
    assert decode_html(None) == ""

def test_russian():
    text = "Научное исследование"
    assert decode_html(text.encode("cp1251"), "cp1251") == text

def test_japanese():
    text = "科学研究"
    assert decode_html(
        text.encode("shift_jis"), "shift_jis"
    ) == text
