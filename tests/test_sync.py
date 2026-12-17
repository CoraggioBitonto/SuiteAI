from suiteai_mcp import sync as sync_module
from suiteai_mcp.bitonto import ActRecord
from suiteai_mcp.storage import Archive
from suiteai_mcp.sync import SyncService


class FakeSource:
    """Two albo cards; records which detail pages would be opened."""
    cards = {"card-1": "https://example.org/a1.pdf", "card-2": "https://example.org/a2.pdf"}

    def __init__(self):
        self.opened = []

    def discover(self, category, limit=100, known_card=None):
        self.skipped_known, result = 0, []
        for card, url in list(self.cards.items())[:limit]:
            if known_card and known_card(card):
                self.skipped_known += 1
                continue
            self.opened.append(card)
            result.append(ActRecord(url, category, card, card_url=card))
        return result


def test_archived_cards_are_not_opened_again(tmp_path, monkeypatch):
    monkeypatch.setattr(sync_module, "download_text", lambda url: (b"%PDF-", "application/pdf"))
    monkeypatch.setattr(sync_module, "pdf_text", lambda content: "[pagina 1]\ntesto")
    service = SyncService(Archive(tmp_path))
    service.source = FakeSource()

    first = service.ensure(["determinations"])
    assert (first["downloaded"], first["skipped_existing"]) == (2, 0)
    second = service.ensure(["determinations"])
    assert (second["downloaded"], second["skipped_existing"], second["discovered"]) == (0, 2, 2)
    assert service.source.opened == ["card-1", "card-2"]


def test_failed_card_is_retried(tmp_path, monkeypatch):
    def download(url):
        if url.endswith("a2.pdf"):
            raise RuntimeError("timeout")
        return b"%PDF-", "application/pdf"
    monkeypatch.setattr(sync_module, "download_text", download)
    monkeypatch.setattr(sync_module, "pdf_text", lambda content: "[pagina 1]\ntesto")
    service = SyncService(Archive(tmp_path))
    service.source = FakeSource()

    assert service.ensure(["determinations"])["errors"]
    service.source.opened.clear()
    service.ensure(["determinations"])
    assert service.source.opened == ["card-2"]
