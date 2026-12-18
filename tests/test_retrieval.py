from services.document_service import Vault, Doc
import pytest


def test_index(tmp_path):
    v = Vault(tmp_path)
    m = Doc(id="A", version="1", title="Test")
    v.save(m, "source.md", b"Inspection every 5 days. Tea break.")
    with pytest.raises(ValueError):
        v.save(
            m.model_copy(update={"id": "B"}),
            "copy.txt",
            b"Inspection every 5 days. Tea break.",
        )
    v.rebuild()
    assert (
        "Inspection"
        in v.rows()[next(iter(v.index.search("inspection interval", 1)))]["text"]
    )
    v.delete("A")
    assert not v.index.search("tea", 2)
