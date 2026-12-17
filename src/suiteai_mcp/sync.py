from __future__ import annotations

import json
import hashlib
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from .bitonto import BitontoSource, download_text, minutes_key, pdf_text
from .storage import Archive, sha256_file


_lock = threading.Lock()


def _older_than(act_date: str | None, days: int) -> bool:
    try:
        date = datetime.strptime(act_date or "", "%d/%m/%Y").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    return (datetime.now(timezone.utc) - date).days > days


class SyncService:
    def __init__(self, archive: Archive | None = None):
        self.archive = archive or Archive()
        self.source = BitontoSource()
        self.state_path = self.archive.root / "sync-state.json"

    def ensure(self, categories: list[str], limit: int = 100) -> dict[str, object]:
        """Synchronize new official acts. Safe to call before every MCP operation."""
        with _lock:
            discovered = downloaded = skipped = 0
            errors: list[str] = []
            for category in categories:
                try:
                    acts = self.source.discover(
                        category, limit=limit,
                        known_card=lambda card, c=category: self.archive.has_card(card, c))
                    discovered += len(acts) + self.source.skipped_known
                    skipped += self.source.skipped_known
                    failed_cards: set[str] = set()
                    # The same session minutes are attached, under different URLs, to every
                    # deliberation of that session: download them once.
                    known_minutes = ({minutes_key(r["title"]) for r in self.archive.search(category=category, limit=1000)}
                                     if category == "council_transcripts" else set())
                    for act in acts:
                        if self.archive.has_url(act.url) or minutes_key(act.title) in known_minutes:
                            skipped += 1
                            continue
                        try:
                            content, _ = download_text(act.url)
                            filename = hashlib.sha256(content).hexdigest() + '.pdf'
                            path = self.archive.root / "documents" / filename
                            path.write_bytes(content)
                            self.archive.upsert({
                                "url": act.url, "category": category, "title": act.title,
                                "act_number": act.act_number, "act_date": act.act_date,
                                "subject": act.subject, "local_path": str(path),
                                "sha256": sha256_file(path), "text": pdf_text(content),
                                "attachments": act.attachments or [],
                            })
                            downloaded += 1
                        except Exception as exc:
                            failed_cards.update([act.card_url, *(act.related_cards or [])])
                            errors.append(f"{act.url}: {exc}")
                    # A card is skipped next time only if all its acts are archived.
                    cards = {c for act in acts for c in [act.card_url, *(act.related_cards or [])] if c}
                    for card in cards - failed_cards:
                        self.archive.mark_card(card, category)
                    # A deliberation without minutes older than 60 days will not get them any more.
                    for card, act_date in getattr(self.source, "empty_cards", []):
                        if _older_than(act_date, days=60):
                            self.archive.mark_card(card, category)
                except Exception as exc:
                    errors.append(f"{category}: {exc}")
            result = {
                "synced_at": datetime.now(timezone.utc).isoformat(),
                "categories": categories, "discovered": discovered,
                "downloaded": downloaded, "skipped_existing": skipped,
                "errors": errors,
            }
            self.state_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
            return result
