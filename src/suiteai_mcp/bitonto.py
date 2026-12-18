from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup


BASE = "https://bitonto.trasparenza-valutazione-merito.it"
LIST = "/web/trasparenza/albo-pretorio"
ARCHIVE = "/web/trasparenza/storico-atti"  # "Archivio Atti": every act, also after publication ends
PORTLET = "jcitygovalbopubblicazioni_WAR_jcitygovalbiportlet"
CATEGORIES = {
    "determinations": ("1452890704", "DETERMINAZIONI DAL 02-01-2025"),
    # Registro distinto dalle determine: numeri propri (es. 2026: determina 1345, liquidazione 1724).
    "liquidations": ("1452890709", "LIQUIDAZIONI DAL 02-01-2025"),
    "council_deliberations": ("1182551", "DELIBERA DI CONSIGLIO"),
    "executive_deliberations": ("1182545", "DELIBERA DI GIUNTA"),
}


@dataclass
class ActRecord:
    url: str
    category: str
    title: str
    act_number: str | None = None
    act_date: str | None = None
    subject: str | None = None
    attachments: list[str] | None = None
    card_url: str | None = None
    related_cards: list[str] | None = None  # other acts carrying the same document


class BitontoSource:
    headers = {"User-Agent": "SuiteAI-MCP/0.1 (+public-records-research)"}

    @staticmethod
    def minutes_attachments(soup):
        """Select by attachment name, never by the parent act's subject."""
        import base64
        records = []
        for row in soup.select('tr[data-chiave-allegato]'):
            cell = row.select_one('td')
            name = cell.get_text(' ', strip=True) if cell else ''
            if not is_minutes_name(name):
                continue
            urls = []
            for a in row.select('a[onclick]'):
                match = re.search(r"atob\('([^']+)'\)", a.get('onclick', ''))
                if match:
                    urls.append(base64.b64decode(match[1]).decode())
            if urls:
                records.append((name, next((u for u in urls if 'downloadSigned=false' in u), urls[0])))
        return records

    @staticmethod
    def parse_archive_csv(text: str) -> list[dict[str, str]]:
        """Rows of the archive's "Esporta in OpenFormat" CSV, newest first."""
        return list(csv.DictReader(io.StringIO(text.lstrip('\ufeff'))))

    def archive_rows(self, category: str, client: httpx.Client) -> list[dict[str, str]]:
        """Every act of a category in the Archivio Atti, through its CSV export (one request)."""
        category_id, _ = CATEGORIES[category]
        url = (f"{BASE}{ARCHIVE}?p_p_id={PORTLET}&p_p_lifecycle=1&p_p_state=normal&p_p_mode=view"
               f"&p_p_col_id=column-1&p_p_col_pos=1&p_p_col_count=2&_{PORTLET}_action=eseguiFiltro"
               f"&_{PORTLET}_categoriaId={category_id}")
        response = client.get(url)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        export = next((a["href"] for a in soup.select("a[href]")
                       if "OpenFormat" in a.get_text() and "csv" in a["href"]), None)
        if not export:
            raise ValueError("Archivio Atti: CSV export link not found")
        response = client.get(urljoin(BASE, export))
        response.raise_for_status()
        return self.parse_archive_csv(response.content.decode("utf-8-sig"))

    def discover_minutes_archive(self, limit: int = 100,
                                 known_card: Callable[[str], bool] | None = None) -> list[ActRecord]:
        """Find council minutes attached to Consiglio deliberations in the whole Archivio Atti.

        Opens at most `limit` deliberation cards not yet known; known ones cost no request, so
        repeated calls walk back through the archive. A session's minutes are attached to every
        deliberation of that session: one record is returned per document, with all its cards.
        Cards without minutes are listed in `self.empty_cards` as (card, act date).
        """
        self.skipped_known, self.empty_cards = 0, []
        by_name: dict[str, ActRecord] = {}
        with httpx.Client(timeout=30, follow_redirects=True, headers=self.headers) as client:
            opened = 0
            for row in self.archive_rows("council_deliberations", client):
                card = row.get("Url atto") or ""
                if not card:
                    continue
                if known_card and known_card(card):
                    self.skipped_known += 1
                    continue
                if opened >= limit:
                    break
                opened += 1
                detail = client.get(card)
                if detail.status_code != 200:
                    continue
                minutes = self.minutes_attachments(BeautifulSoup(detail.text, "html.parser"))
                if not minutes:
                    self.empty_cards.append((card, row.get("Data atto")))
                for name, url in minutes:
                    key = minutes_key(name)
                    if key in by_name:
                        by_name[key].related_cards.append(card)
                        continue
                    by_name[key] = ActRecord(url, "council_transcripts", name, row.get("Numero"),
                                             row.get("Data atto"), row.get("Oggetto"), [card], card, [card])
        return list(by_name.values())

    def _category_url(self, category: str) -> str:
        category_id, _ = CATEGORIES[category]
        return (f"{BASE}{LIST}?p_p_id={PORTLET}&p_p_lifecycle=1&p_p_state=normal&p_p_mode=view"
                f"&p_p_col_id=column-1&p_p_col_count=1&_{PORTLET}_action=eseguiFiltro"
                f"&_{PORTLET}_categoriaId={category_id}")

    def discover(self, category: str, limit: int = 100,
                 known_card: Callable[[str], bool] | None = None) -> list[ActRecord]:
        """Examine up to `limit` albo cards, newest first, and return their acts.

        Cards for which `known_card(url)` is true are already archived: their detail page
        is not opened again, they count toward `limit` and are tallied in `self.skipped_known`.
        """
        self.skipped_known, self.empty_cards = 0, []
        if category == 'council_transcripts':
            return self.discover_minutes_archive(limit, known_card)
        minutes = False
        if minutes:
            category = 'council_deliberations'
        category_id, label = CATEGORIES[category]
        with httpx.Client(timeout=30, follow_redirects=True, headers=self.headers) as client:
            result: list[ActRecord] = []
            seen: set[str] = set()
            next_url = self._category_url(category)
            visited_pages: set[tuple[str, ...]] = set()
            examined = 0
            while next_url and examined < limit:
                response = client.get(next_url)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                signature = tuple(a['href'] for a in soup.select('a[href*="/papca/display/"]'))
                if signature in visited_pages:
                    break
                visited_pages.add(signature)
                for link in soup.select('a[href*="/papca/display/"]'):
                    card = urljoin(BASE, link["href"])
                    if card in seen:
                        continue
                    seen.add(card)
                    if examined >= limit:
                        break
                    examined += 1
                    if known_card and known_card(card):
                        self.skipped_known += 1
                        continue
                    detail = client.get(card)
                    if detail.status_code != 200:
                        continue
                    detail_soup = BeautifulSoup(detail.text, "html.parser")
                    fields = {}
                    for row in detail_soup.select("tr"):
                        cells = row.select("td")
                        if len(cells) >= 2:
                            fields[cells[0].get_text(" ", strip=True).lower()] = cells[-1].get_text(" ", strip=True)
                    if minutes:
                        for name, url in self.minutes_attachments(detail_soup):
                            result.append(ActRecord(url, 'council_transcripts', name,
                                fields.get('numero atto'), fields.get('data atto'), fields.get('oggetto'), [card], card))
                        continue
                    attachments = []
                    for anchor in detail_soup.select("a[onclick]"):
                        match = re.search(r"atob\('([^']+)'\)", anchor.get("onclick", ""))
                        if match:
                            import base64
                            attachments.append(base64.b64decode(match.group(1)).decode("utf-8"))
                    if not attachments:
                        continue
                    unsigned = attachments[0].replace('downloadSigned=true', 'downloadSigned=false')
                    if unsigned in attachments:
                        attachments.remove(unsigned)
                        attachments.insert(0, unsigned)
                    number = fields.get("numero atto")
                    result.append(ActRecord(
                        url=attachments[0], category=category,
                        title=f"{label.title()} {number or ''}".strip(),
                        act_number=number, act_date=fields.get("data atto"),
                        subject=fields.get("oggetto"), attachments=attachments, card_url=card,
                    ))
                next_link = soup.select_one('a[href*="paginationAction=NEXT"]')
                next_url = urljoin(BASE, next_link["href"]) if next_link else ""
            return result


def is_minutes_name(name: str) -> bool:
    """Council session minutes, by attachment name only.

    Names start with "Verbale C. C." ("Verbale C.C del 28 11 2026", "Verbale C.C. Monot del ...");
    older sessions use "Verbale Consiglio Comunale del ..." or "VERBALE FIRMATO C.C. DEL ...".
    Auditors' opinions ("Verbale n. 12 Parere ...") and tender minutes are excluded.
    """
    return bool(re.match(r'^verbal[ei]\s+(?:firmato\s+)?(?:c\s*\.\s*c(?:\s*\.)?(?=\s|_|-|\.|$)|consiglio\s+comunale)',
                         name, re.I))


def minutes_key(name: str) -> str:
    """Same document attached to several deliberations: "...signed signed (2)" is the same file."""
    name = re.sub(r'\b(?:signed|rev)\b|\(\d+\)', ' ', name, flags=re.I)
    return ' '.join(name.lower().replace('.', ' ').split())


def download_text(url: str) -> tuple[bytes, str]:
    with httpx.Client(timeout=60, follow_redirects=True, headers=BitontoSource.headers) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.content, response.headers.get("content-type", "")


def pdf_text(content: bytes) -> str:
    import fitz
    if not content.lstrip().startswith(b'%PDF-'):
        raise ValueError('Not a PDF: download the unsigned PDF version, not the PKCS#7 envelope')
    with fitz.open(stream=content, filetype="pdf") as document:
        text = '\n'.join(f'[pagina {i + 1}]\n{page.get_text()}' for i, page in enumerate(document))
        if not any(page.get_text().strip() for page in document):
            raise ValueError('PDF without extractable text: OCR required')
        return text
