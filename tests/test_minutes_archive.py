"""Council minutes from the Archivio Atti (storico-atti), not only acts still on the albo."""
import base64
import pytest
from bs4 import BeautifulSoup
from suiteai_mcp import sync as sync_module
from suiteai_mcp.bitonto import BitontoSource, is_minutes_name, minutes_key
from suiteai_mcp.storage import Archive
from suiteai_mcp.sync import SyncService


# Attachment names seen on real Consiglio deliberations, 2024-2026.
@pytest.mark.parametrize('name', [
    'Verbale C.C del 28 11 2026  signed signed',
    'Verbale C.C. del 12.05.2025 signed signed',
    "Verbale C.C. dell'11 11 2025 signed signed (2)",
    'Verbale C.C. Monot del 25.03.2026 signed signed',
    'Verbale C.C. del 22.09.2026  signed 1 signed',
    'Verbale Consiglio Comunale del 13.11.2024 signed signed',
    'Verbale Consiglio Comunale 12.04.2025 signed signed',
    'Verbale Consiglio Comunaledel 28 07 2025 signed signed',
    'Verbale Consiglio Comunale del 09.10.2026   SEDUTA DESERTA',
    'VERBALE FIRMATO C.C. DEL 19.12.2024',
    'Verbali C. C. 12.pdf',
])
def test_minutes_names(name):
    assert is_minutes_name(name)


@pytest.mark.parametrize('name', [
    'Verbale n. 12   Parere debito fuori bilancio proposta 45',
    '3 verbale 2026 PARERE DFB lett A',
    'Verbale n. 7   Parere variazione bilancio 2026   Proposta 31',
    'Verbale di gara',
    'Delibera Verbali C. C.',
    'Convocazione C. C.',
    'Pdf del testo dlc 00065 28 11 2026.doc',
    'Delibera di Consiglio n. 00065/2026',
])
def test_not_minutes_names(name):
    assert not is_minutes_name(name)


def test_same_minutes_on_several_deliberations_share_a_key():
    assert minutes_key("Verbale C.C. dell'11 11 2025 signed signed (2)") == minutes_key("Verbale C.C. dell'11 11 2025 signed signed")
    assert minutes_key('Verbale C.C. del 12.05.2025 signed signed') != minutes_key('Verbale C.C. del 29 09 2025 signed signed')


def test_archive_csv_export_is_parsed():
    text = ('\ufeff"Oggetto","Anno","Numero","Data atto","Titolo sottocategoria","Url atto"\n'
            '"SEDUTA DEL 28.11.2026","2026","65","28/11/2026","DELIBERA DI CONSIGLIO",'
            '"https://bitonto.trasparenza-valutazione-merito.it/web/trasparenza/papca-ap/-/papca/display/10724033"\n')
    (row,) = BitontoSource.parse_archive_csv(text)
    assert row['Numero'] == '65' and row['Url atto'].endswith('/10724033')


def card_html(*names):
    rows = ''
    for i, name in enumerate(names):
        url = base64.b64encode(f'https://example.org/{abs(hash(name))}?downloadSigned=false'.encode()).decode()
        rows += f'<tr data-chiave-allegato="{i}"><td>{name}</td><td><a onclick="atob(\'{url}\')">PDF</a></td></tr>'
    return f'<table>{rows}</table>'


class FakeResponse:
    def __init__(self, text):
        self.text, self.status_code = text, 200


class FakeClient:
    def __init__(self, pages, opened):
        self.pages, self.opened = pages, opened

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get(self, url):
        self.opened.append(url)
        return FakeResponse(self.pages[url])


ROWS = [  # newest first, as in the archive export
    {'Url atto': 'card-65', 'Numero': '65', 'Data atto': '28/11/2026', 'Oggetto': 'Seduta deserta'},
    {'Url atto': 'card-54', 'Numero': '54', 'Data atto': '20/10/2026', 'Oggetto': 'Variazione n. 18'},
    {'Url atto': 'card-55', 'Numero': '55', 'Data atto': '20/10/2026', 'Oggetto': 'Nomina consigliere'},
    {'Url atto': 'card-12', 'Numero': '12', 'Data atto': '20/03/2025', 'Oggetto': 'Atto senza verbale'},
]
PAGES = {
    'card-65': card_html('Delibera di Consiglio n. 00065/2026', 'Verbale C.C del 28 11 2026  signed signed'),
    'card-54': card_html('Verbale n. 3 Parere variazione bilancio', 'Verbale Consiglio Comunale del 20.10.2026 signed signed'),
    'card-55': card_html('Verbale Consiglio Comunale del 20.10.2026 signed signed (2)'),
    'card-12': card_html('Delibera di Consiglio n. 00012/2025'),
}


@pytest.fixture
def source(monkeypatch):
    opened = []
    monkeypatch.setattr('suiteai_mcp.bitonto.httpx.Client', lambda **kw: FakeClient(PAGES, opened))
    src = BitontoSource()
    monkeypatch.setattr(src, 'archive_rows', lambda category, client: ROWS)
    src.opened = opened
    return src


def test_archive_minutes_are_found_and_deduplicated(source):
    records = source.discover('council_transcripts', limit=10)
    assert [(r.title, r.act_number) for r in records] == [
        ('Verbale C.C del 28 11 2026  signed signed', '65'),
        ('Verbale Consiglio Comunale del 20.10.2026 signed signed', '54')]
    assert records[1].related_cards == ['card-54', 'card-55']
    assert source.empty_cards == [('card-12', '20/03/2025')]


def test_limit_counts_only_cards_actually_opened(source):
    known = {'card-65', 'card-54'}
    records = source.discover('council_transcripts', limit=1, known_card=known.__contains__)
    assert source.skipped_known == 2 and source.opened == ['card-55']
    assert [r.act_number for r in records] == ['55']


def test_sync_walks_back_through_the_archive(tmp_path, monkeypatch, source):
    monkeypatch.setattr(sync_module, 'download_text', lambda url: (b'%PDF-', 'application/pdf'))
    monkeypatch.setattr(sync_module, 'pdf_text', lambda content: '[pagina 1]\nIl Presidente dichiara aperta la seduta')
    service = SyncService(Archive(tmp_path))
    service.source = source
    first = service.ensure(['council_transcripts'], limit=2)
    assert first['downloaded'] == 2
    source.opened.clear()
    second = service.ensure(['council_transcripts'], limit=2)
    # card-55 carries the minutes already downloaded from card-54: not downloaded again.
    assert source.opened == ['card-55', 'card-12'] and second['downloaded'] == 0
    source.opened.clear()
    service.ensure(['council_transcripts'], limit=2)
    assert source.opened == []  # card-12 is older than 60 days and has no minutes
    rows = service.archive.search(category='council_transcripts', limit=10)
    assert sorted(r['act_number'] for r in rows) == ['54', '65']
