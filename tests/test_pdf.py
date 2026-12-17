import pytest
import fitz
from suiteai_mcp.bitonto import pdf_text

def test_reject_signed_envelope():
    with pytest.raises(ValueError, match='Not a PDF'):
        pdf_text(b'\x30\x80signed envelope')

def test_pdf_preserves_pages():
    with fitz.open() as doc:
        doc.new_page().insert_text((72,72), 'Beneficiario esempio: EUR 123,00')
        text = pdf_text(doc.tobytes())
    assert '[pagina 1]' in text
    assert 'EUR 123,00' in text
