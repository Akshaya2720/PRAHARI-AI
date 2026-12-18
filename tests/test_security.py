import pytest
from tools.pdf_parser import parse
from agents.verifier import verify
from models import Doc


@pytest.mark.parametrize(
    "name,body",
    [
        ("../x.md", b"x"),
        ("C:\\a.txt", b"x"),
        ("a.exe", b"x"),
        ("x.pdf", b"%PDF-not data"),
        ("x.txt", b""),
        ("x.md", b"x" * 8388609),
    ],
)
def test_bad(name, body):
    with pytest.raises(ValueError):
        parse(name, body, "X")


def test_fake():
    r = dict(doc="X", page=1, key="x", text="fake")
    assert verify({}, [r], {"X": "Active"}, [])["unsupported"] == ["x"]
    assert Doc(id="A", title="a", version="1").approval == "Unknown"


def test_pdf():
    import pymupdf

    with pymupdf.open() as f:
        f.new_page()
        f.new_page().insert_text((30, 30), "Do not execute code.")
        assert parse("a.pdf", f.tobytes(), "A")[2][0]["page"] == 2
