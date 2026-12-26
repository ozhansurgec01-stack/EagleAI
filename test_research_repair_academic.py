from eagle_teacher.academic_discovery import resolve_doi

class Response:
    def __init__(self,target,status=302):
        self.status_code=status
        self.headers={"Location":target}
        self.closed=False

    def close(self):
        self.closed=True

def test_approved_publisher():
    target="https://www.nature.com/articles/example"
    response=Response(target)

    def get(url,**kwargs):
        assert kwargs["allow_redirects"] is False
        assert kwargs["stream"] is True
        return response

    assert resolve_doi(
        "https://doi.org/10.1234/example",
        get=get
    )==target
    assert response.closed

def test_untrusted_targets():
    targets=[
        "http://www.nature.com/articles/example",
        "https://www.nature.com.evil.example/article",
        "https://127.0.0.1/article",
        "https://169.254.169.254/article",
        "https://www.nature.com/api/example",
        "https://www.nature.com/article.pdf",
        "https://www.nature.com/a/../b",
        "https://www.nature.com/a?token=x",
        "https://unknown.example/article",
        "/relative/article",
        None,
    ]

    for target in targets:
        assert resolve_doi(
            "https://doi.org/10.1234/example",
            get=lambda *a,**k:Response(target)
        ) is None

def test_invalid_input_no_network():
    def forbidden(*args,**kwargs):
        raise AssertionError("Network called")

    for url in [
        "http://doi.org/10.1234/example",
        "https://doi.org.evil.example/10.1234/a",
        "https://doi.org/10.1234/a?x=1",
        "https://doi.org/10.1234/../a",
        "https://doi.org/10.1234/%2e%2e",
        "https://doi.org@evil.example/10.1234/a",
        "https://doi.org/not-a-doi",
    ]:
        assert resolve_doi(url,get=forbidden) is None

def test_no_redirect():
    assert resolve_doi(
        "https://doi.org/10.1234/example",
        get=lambda *a,**k:Response(None,200)
    ) is None

def test_network_failure():
    def failed(*args,**kwargs):
        raise TimeoutError()

    assert resolve_doi(
        "https://doi.org/10.1234/example",
        get=failed
    ) is None


from types import SimpleNamespace
from eagle_teacher.academic_discovery import discover

def request_example():
    return SimpleNamespace(
        kind="mechanism",
        subject="hydraulic pump",
        label="Hydraulic pump",
        alternate_label="",
        related="",
        related_label="",
        focus=""
    )

class AcademicResponse(Response):
    def __init__(self,rows,status=200):
        super().__init__(None,status)
        self.rows=rows

    def json(self):
        return {"results":self.rows}

def record(title,url=None,doi=None):
    return {
        "display_name":title,
        "doi":doi,
        "primary_location":{
            "landing_page_url":url
        },
        "locations":[]
    }

def test_discovery_relevance():
    rows=[
        record(
            "Hydraulic pump operating principles",
            "https://www.asme.org/articles/hydraulic-pump"
        ),
        record(
            "History of photography",
            "https://www.nature.com/articles/photography"
        ),
        record(
            "Hydraulic pump operation",
            "https://unknown.example/hydraulic-pump"
        )
    ]

    result=discover(
        request_example(),
        get=lambda *a,**k:AcademicResponse(rows)
    )

    assert result==[
        "https://www.asme.org/articles/hydraulic-pump"
    ]

def test_discovery_doi_recovery():
    rows=[
        record(
            "Hydraulic pump operating principles",
            doi="https://doi.org/10.1234/pump"
        )
    ]

    target="https://www.asme.org/articles/hydraulic-pump"

    result=discover(
        request_example(),
        get=lambda *a,**k:AcademicResponse(rows),
        resolver=lambda url:target
    )

    assert result==[target]

def test_discovery_publisher_limit():
    rows=[
        record(
            "Hydraulic pump operating principles",
            "https://www.asme.org/articles/pump-"+str(i)
        )
        for i in range(10)
    ]

    result=discover(
        request_example(),
        get=lambda *a,**k:AcademicResponse(rows)
    )

    assert len(result)==2

def test_discovery_resolution_limit():
    calls=[]

    rows=[
        record(
            "Hydraulic pump operating principles",
            doi="https://doi.org/10.1234/pump-"+str(i)
        )
        for i in range(10)
    ]

    def resolver(url):
        calls.append(url)
        return None

    assert discover(
        request_example(),
        get=lambda *a,**k:AcademicResponse(rows),
        resolver=resolver
    )==[]

    assert len(calls)==3

def test_discovery_unavailable():
    assert discover(
        request_example(),
        get=lambda *a,**k:AcademicResponse([],429)
    )==[]

def test_discovery_unsafe_resolved_target():
    rows=[
        record(
            "Hydraulic pump operating principles",
            doi="https://doi.org/10.1234/pump"
        )
    ]

    assert discover(
        request_example(),
        get=lambda *a,**k:AcademicResponse(rows),
        resolver=lambda u:"https://127.0.0.1/pump"
    )==[]
