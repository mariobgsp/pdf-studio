from app.tools import TOOLS


def test_registry_has_all_nine_tools():
    assert set(TOOLS.keys()) == {
        "merge", "split", "compress", "rotate", "unlock",
        "jpg-to-pdf", "pdf-to-jpg", "word-to-pdf", "pdf-to-word",
    }


def test_registry_specs_have_handlers():
    assert all(spec.handler is not None for spec in TOOLS.values())
