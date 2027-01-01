"""How knowledge is read, cut and kept up to date."""

import asyncio
from pathlib import Path

import pytest

from ams_ai.domain import Document
from ams_ai.knowledge.chunking import MAX_LENGTH, split
from ams_ai.knowledge.ingestion import Ingestion
from ams_ai.knowledge.sources import FinishedIncidents, Runbooks

FINISHED = {
    "id": "i1",
    "title": "Payments fail",
    "description": "",
    "severity": "CRITICAL",
    "created_at": "2026-12-24T10:00:00Z",
    "service": {"name": "order-service"},
    "alerts": [{"name": "PaymentProviderFailing", "summary": "Payments fail"}],
    "analyses": [{"possible_causes": [{"cause": "Outage at the provider"}]}],
    "notes": ["I called omar@example.com, the certificate was too old"],
    "decisions": [],
}


class StubIncidents:
    def __init__(self, *incidents):
        self.incidents = incidents

    async def finished(self):
        return self.incidents


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "redis.md").write_text("# RedisDown\n\n## Solutions\n\nStart it")
    (tmp_path / "api.md").write_text("# ServiceDown\n\n## Solutions\n\nStart it")
    return tmp_path


def test_each_section_is_a_passage():
    text = "# RedisDown\n\nIntro\n\n## Checks\n\nLook\n\n## Solutions\n\nStart it"
    passages = split(Document(id="r", kind="runbook", title="Runbook: RedisDown", text=text))
    assert [(passage.section, passage.text) for passage in passages] == [
        ("", "Intro"),
        ("Checks", "Look"),
        ("Solutions", "Start it"),
    ]


def test_long_sections_are_cut_with_an_overlap():
    words = " ".join(f"word{n}" for n in range(500))
    first, second, *_ = split(Document(id="r", kind="runbook", title="Long", text=f"## Checks\n\n{words}"))
    assert len(first.text) <= MAX_LENGTH
    assert first.section == second.section == "Checks"
    assert second.text.split()[0] in first.text


def test_only_changes_are_saved(folder, knowledge):
    ingestion = Ingestion([], knowledge, "model-1")
    source = Runbooks(folder)
    asyncio.run(ingestion.update(source))
    assert knowledge.saved == ["runbook/api", "runbook/redis"]

    asyncio.run(ingestion.update(source))
    assert len(knowledge.saved) == 2

    (folder / "api.md").write_text("# ServiceDown\n\nNew text")
    (folder / "redis.md").unlink()
    asyncio.run(ingestion.update(source))
    assert knowledge.saved[2:] == ["runbook/api"]
    assert knowledge.fingerprint_of.keys() == {"runbook/api"}


def test_a_new_embedding_model_means_new_embeddings_for_everything(folder, knowledge):
    asyncio.run(Ingestion([], knowledge, "model-1").update(Runbooks(folder)))
    asyncio.run(Ingestion([], knowledge, "model-2").update(Runbooks(folder)))
    assert len(knowledge.saved) == 4


def test_a_finished_incident_becomes_knowledge_without_addresses():
    [document] = asyncio.run(FinishedIncidents(StubIncidents(FINISHED)).documents())
    assert document.title == "Incident of 2026-12-24: Payments fail"
    assert "the certificate was too old" in document.text
    assert "omar" not in document.text


def test_the_ai_does_not_learn_from_itself():
    only_ai = FINISHED | {"notes": []}
    assert asyncio.run(FinishedIncidents(StubIncidents(only_ai)).documents()) == []


def test_there_is_a_runbook_for_every_alert():
    alerts = Path("../../infrastructure/prometheus/alerts.yml")
    if not alerts.exists():
        pytest.skip("Only the folder ai/ams-agents is here, as in the Docker image")
    names = [line.split()[-1] for line in alerts.read_text().splitlines() if "- alert:" in line]
    titles = " ".join(document.title for document in asyncio.run(Runbooks(Path("runbooks")).documents()))
    assert [name for name in names if name not in titles] == []
