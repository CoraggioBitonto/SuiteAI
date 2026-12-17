import base64
import pytest
from bs4 import BeautifulSoup
from suiteai_mcp.bitonto import BitontoSource
from suiteai_mcp.analysis import analyze, compare

def document(text, category='determinations'):
    return dict(id=1, url='https://example.org/act', text=text, category=category)

def test_strict_minutes_attachment():
    encoded = base64.b64encode(b'https://example.org/?downloadSigned=false').decode()
    rows = ''.join(f'''<tr data-chiave-allegato="1"><td>{name}</td><td><a onclick="atob('{encoded}')">PDF</a></td></tr>'''
                   for name in ['Verbali C. C. 12.pdf', 'Verbale C.C del 28 11 2026  signed signed', 'Convocazione C. C.',
                                 'Verbale di gara', 'Delibera Verbali C. C.', 'Verbale C.Cxyz'])
    result = BitontoSource.minutes_attachments(BeautifulSoup(rows, 'html.parser'))
    assert [r[0] for r in result] == ['Verbali C. C. 12.pdf', 'Verbale C.C del 28 11 2026  signed signed']

def test_amounts_are_not_totalled_and_future_is_not_payment():
    result = analyze(document('[pagina 2]\nDETERMINA\n1. AFFIDARE alla ditta Alfa, per € 100,00 oltre IVA € 22,00.\n2. RISERVARSI di liquidare con separato atto.'))
    assert result['operations'][0]['beneficiary_candidate'] == 'Alfa'
    assert [a['value'] for a in result['operations'][0]['amounts']] == ['100.00', '22.00']
    assert result['operations'][0]['evidence']['page'] == 2
    assert result['classification'] == 'no_liquidation_order_detected'
    assert result['operations'][1]['type'] == 'future_liquidation'

def test_comparison_requires_minutes_and_evidence():
    with pytest.raises(ValueError):
        compare(document('scuola'), document('scuola'), 'scuola')
    r = compare(document('[pagina 1]\nscuola', 'council_transcripts'), document('altro'), 'scuola')
    assert r['verdict'] == 'insufficient_evidence'
