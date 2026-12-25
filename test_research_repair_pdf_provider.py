import pytest

from io import BytesIO
from email.message import Message
from urllib.error import HTTPError

from eagle_teacher.pdf_provider import fetch_pdf, pdf_group
from eagle_teacher.pdf_reader import MAX_BYTES
from test_research_repair_pdf_reader import make_pdf

URL = "https://web.mit.edu/course/lesson.pdf"


class Response(BytesIO):
    status = 200

    def __init__(self, data, url=URL, mime="application/pdf",
                 length=None, encoding=None):
        super().__init__(data)
        self.url = url
        self.headers = Message()
        self.headers["Content-Type"] = mime

        if length is not None:
            self.headers["Content-Length"] = str(length)

        if encoding:
            self.headers["Content-Encoding"] = encoding

    def geturl(self):
        return self.url


class Opener:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def open(self, request, timeout):
        self.calls.append(request.full_url)
        response = self.responses.pop(0)

        if isinstance(response, Exception):
            raise response

        return response


def redirect(target):
    headers = Message()
    headers["Location"] = target

    return HTTPError(
        URL, 302, "Redirect", headers, BytesIO()
    )


def test_download_and_read():
    data = make_pdf("Academic document evidence")
    result = fetch_pdf(URL, opener=Opener(Response(data)))

    assert result["status"] == "read"
    assert "Academic document evidence" in result["text"]
    assert result["source_url"] == URL


@pytest.mark.parametrize("response,status", [
    (Response(b"html", mime="text/html"), "content_type_rejected"),
    (Response(b"fake pdf"), "invalid_document"),
    (Response(b"", length=MAX_BYTES+1), "size_limit"),
    (Response(b"", length=-1), "invalid_length"),
    (Response(b"", encoding="gzip"), "encoding_rejected"),
    (Response(b"", url="https://evil.example/a.pdf"), "policy_rejected"),
])
def test_rejected_documents(response, status):
    def forbidden(data):
        pytest.fail("Rejected document reached extractor")

    result = fetch_pdf(
        URL, opener=Opener(response), extractor=forbidden
    )

    assert result["status"] == status
    assert result["text"] == ""


def test_cross_publisher_redirect():
    opener = Opener(
        redirect("https://www.nasa.gov/report.pdf")
    )

    assert fetch_pdf(URL, opener=opener)["status"] == "redirect_rejected"
    assert len(opener.calls) == 1


def test_same_publisher_redirect():
    target = "https://ocw.mit.edu/report.pdf"
    opener = Opener(
        redirect(target),
        Response(make_pdf("Valid redirected document"), url=target)
    )

    result = fetch_pdf(URL, opener=opener)

    assert result["status"] == "read"
    assert result["source_url"] == target


@pytest.mark.parametrize("code,status", [
    (403, "access_denied"),
    (404, "not_found"),
    (429, "rate_limited"),
])
def test_http_errors(code, status):
    error = HTTPError(
        URL, code, "Error", Message(), BytesIO()
    )

    assert fetch_pdf(URL, opener=Opener(error))["status"] == status


@pytest.mark.parametrize("url", [
    URL + "?x=.pdf",
    URL + "#page.pdf",
    "http://web.mit.edu/report.pdf",
    "https://web.mit.edu.fake.com/report.pdf",
])
def test_rejected_addresses(url):
    assert pdf_group(url) is None

    opener = Opener()
    assert fetch_pdf(url, opener=opener)["status"] == "policy_rejected"
    assert opener.calls == []
