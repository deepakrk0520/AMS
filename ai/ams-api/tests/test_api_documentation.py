"""The documents in docs/api are written by hand. This finds what is missing in them."""

from pathlib import Path

import pytest

from ams.main import app


def test_the_documentation_names_every_endpoint():
    document = Path("../../docs/api/ams-api.md")
    if not document.exists():
        pytest.skip("Only the folder ai/ams-api is here, as in the Docker image")
    text = document.read_text()
    paths = [path.removeprefix("/api/v1") for path in app.openapi()["paths"] if path.startswith("/api/")]
    assert [path for path in paths if f"`{path}`" not in text] == []
