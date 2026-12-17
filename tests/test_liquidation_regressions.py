import pytest
from suiteai_mcp.analysis import analyze

@pytest.mark.parametrize('clause,expected', [
 ('LIQUIDARE alla ditta Alfa, euro 100,00.', 'liquidation_order'),
 ('Non liquidare alla ditta Alfa, euro 100,00.', 'no_liquidation_order_detected'),
 ('DI NON LIQUIDARE alla ditta Alfa, euro 100,00.', 'no_liquidation_order_detected'),
 ('RISERVARSI di liquidare con successivo atto.', 'no_liquidation_order_detected'),
 ('LIQUIDARE le somme con separato atto.', 'no_liquidation_order_detected'),
 ('IMPEGNARE euro 100,00. La liquidazione avverrà successivamente.', 'no_liquidation_order_detected'),
])
def test_liquidation_scope(clause, expected):
    text = '[pagina 1]\nPremesso che era necessario liquidare euro 800,00.\nDETERMINA\n1. ' + clause
    result = analyze(dict(id=1, url='fixture', text=text))
    assert result['classification'] == expected

def test_missing_dispositive_is_explicit():
    result = analyze(dict(id=1, url='fixture', text='LIQUIDARE euro 100,00'))
    assert result['classification'] == 'unclassified_no_operative_section'

def test_cross_page_clause_and_negation():
    result = analyze(dict(id=1, url='fixture', text='[pagina 2]\nDETERMINA\n1. AFFIDARE alla ditta Alfa,\n[pagina 3]\nper euro 120,00.\n2. Non liquidare.'))
    assert len(result['operations']) == 1
    assert result['operations'][0]['evidence']['page'] == 2
    assert result['operations'][0]['beneficiary_candidate'] == 'Alfa'
