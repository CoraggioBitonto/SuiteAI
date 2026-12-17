"""Offline acceptance checks against the manually reviewed official batch.

Corpus is local/ignored; CI without the corpus explicitly skips these tests.
Expected facts come from the operative clauses, not extractor output.
"""
import json
from pathlib import Path
import pytest
from suiteai_mcp.analysis import analyze

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / '.suiteai-data/review-50/manifest.json'
pytestmark = pytest.mark.skipif(not MANIFEST.exists(), reason='Official local corpus unavailable')

# number, beneficiary substring, amount, semantic role
EXPECTED = [
 ('1945','IL SALICE','2300.00','net'), ('1945','IL SALICE','2806.00','total'),
 ('1941','Golem Net','1890.00','net'),
 ('1940','Rosalba Castellano','12000.00','net'), ('1940','Rosalba Castellano','480.00','pension'),
 ('1940','Rosalba Castellano','12480.00','total'),
 ('1934','Linea Ufficio','293.00','net'), ('1933','MAGGIOLI','5435.10','total'),
 ('1930','WI-GO','3900.00','net'), ('1917','Namirial','22500.00','net'),
 ('1917','Namirial','5000.00','exempt_component'), ('1924','Maggioli','730.00','annual_net'),
 ('1923','SOLUTIKA','7930.00','total'), ('1922','AP&P','73357.20','net'),
 ('1922','Proponti','93075.62','total'), ('1913','ULIXES','136500.00','net'),
 ('1909','Bagagli','36550.98','total'), ('1902','CONVERGE','9166.50','net'),
 ('1902','CONVERGE','8325.00','net'), ('1897','CARBONE MICHELE','16977.63','net'),
 ('1897','CARBONE MICHELE','60911.18','revised_contract_net'),
 ('1891','San Sebastiano','79530.00','total'), ('1891','Eughenia','100030.00','total'),
 ('1891','OPS!','55530.41','total'),
]

def corpus():
    rows = json.loads(MANIFEST.read_text())
    return [{**r, 'id':i, 'text':(ROOT/r['text_file']).read_text()} for i,r in enumerate(rows,1)]

@pytest.mark.parametrize('number,name,value,role', EXPECTED)
def test_reviewed_awards(number,name,value,role):
    doc = next(d for d in corpus() if d['act_number']==number)
    result = analyze(doc)
    assert any(o['type']=='award' and name.casefold() in (o['beneficiary_candidate'] or '').casefold()
               and any(a['value']==value and a['role']==role for a in o['amounts'])
               for o in result['operations'])

def test_all_50_coverage_and_no_false_liquidation():
    docs=corpus()
    assert len(docs)==50
    for d in docs:
        result=analyze(d)
        assert result['classification'] != 'liquidation_order', d['act_number']
        if d['category']=='determinations':
            assert result['operative_section_found'], d['act_number']
        for operation in result['operations']:
            assert operation['evidence']['page'] is not None
            assert operation['evidence']['url']==d['url']
    # Two distinct contracts, and three separate recipients, must stay separate.
    for number,count in [('1902',2),('1891',3)]:
        result=analyze(next(d for d in docs if d['act_number']==number))
        assert len([o for o in result['operations'] if o['type']=='award'])==count
