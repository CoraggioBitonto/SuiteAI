"""Collegamenti tra atti: regole sul testo e caso reale dell'esproprio (C.C. 47/2026)."""
from pathlib import Path

import pytest

from suiteai_mcp.links import find_links, references

FIXTURES = Path(__file__).parent / "fixtures" / "links"


def doc(i, category, number, date, text="", subject=None):
    return {"id": i, "category": category, "act_number": number, "act_date": date, "text": text, "subject": subject}


def refs(text):
    return [(sorted(r["categories"]), r["number"], r["year"], r["general"]) for r in references(text)]


@pytest.mark.parametrize("text,expected", [
    ("previa deliberazione di Giunta Comunale n. 292 del 30.12.2024 – si è costituito",
     (["executive_deliberations"], "292", "2024", False)),
    ("con determinazione del Responsabile del Servizio per i Lavori Pubblici n. 1076/RGD del 28.07.2026;",
     (["determinations"], "1076", "2026", False)),
    ("con determinazione del responsabile del servizio per i lavori pubblici n. 1345/RG del \n29.09.2026 si è",
     (["determinations"], "1345", "2026", False)),
    ("che con D.D. n. 1522/RG del 10/12/2024 è stato stabilito", (["determinations"], "1522", "2024", False)),
    ("DATO ATTO che con deliberazione n. 47 del 22.09.2026 il Consiglio Comunale, come previsto",
     (["council_deliberations"], "47", "2026", False)),
    ("con deliberazione n. 12 del 03.02.2026 la Giunta ha approvato lo schema",
     (["executive_deliberations"], "12", "2026", False)),
    ("vista la D.G.C. n. 45/2025", (["executive_deliberations"], "45", "2025", False)),
    ("vista la DCC n. 9/2026", (["council_deliberations"], "9", "2026", False)),
    ("osservazioni alla delibera di C.C. n. 133 del 05/07/2023, nell'ambito",
     (["council_deliberations"], "133", "2023", False)),
    ("con atto di liquidazione n. 1724 del 01/10/2026", (["liquidations"], "1724", "2026", False)),
    ("Regolamento per la Disciplina dei Contratti (C.C. n.3 del 28.1.94);", (["council_deliberations"], "3", "1994", True)),
    ("la delibera di C.C. n. 7 del 20/03/2026 con la quale è stato approvato il Bilancio di previsione 2026/2028;",
     (["council_deliberations"], "7", "2026", True)),
    ("la delibera di Giunta Comunale n. 122 del 05.06.2026, dichiarata immediatamente esecutiva, con la quale "
     "è stato approvato il Piano Esecutivo di Gestione 2026/2028;", (["executive_deliberations"], "122", "2026", True)),
    ("art. 47 del Regolamento Comunale di contabilità \napprovato con atto di C.C. n. 58 del 23.04.2019);",
     (["council_deliberations"], "58", "2019", True)),
])
def test_reference_forms(text, expected):
    assert refs(text) == [expected]


@pytest.mark.parametrize("text", [
    "con la deliberazione n.27/SEZAUT/2019/QMIG assunta nell'adunanza",  # Corte dei conti
    "indennità determinata con decreto di esproprio n. 49 del 01.10.2024",
    "la somma già determinata nel decreto prot. n. 123 del 2024",
    "delibera di Consiglio Comunale secondo la periodicità stabilita (art. 47 del Regolamento)",
    "Sentenza C.d.A. Bari n. 780/2026",
])
def test_not_references(text):
    assert refs(text) == []


def test_determine_and_liquidations_have_separate_numbers():
    docs = [doc(1, "determinations", "1724", "05/10/2026"), doc(2, "liquidations", "1724", "01/10/2026"),
            doc(3, "determinations", "50", "01/12/2026", "vista la determinazione dirigenziale n. 1724 del 05.10.2026")]
    result = find_links(docs)
    [case] = result["cases"]
    assert {d["id"] for d in case["documents"]} == {1, 3}


def test_shared_cig_and_cup_are_strong_budget_chapter_weak():
    docs = [doc(1, "determinations", "10", "01/02/2026", "affidamento CIG BC29A22AEB capitolo 1900"),
            doc(2, "liquidations", "20", "01/03/2026", "liquidazione - CIG: BC29A22AEB"),
            doc(3, "determinations", "30", "01/04/2026", "CUP D51B18001130004 imputazione cap. 1900"),
            doc(4, "council_deliberations", "5", "01/05/2026", "progetto CUP D51B18001130004")]
    result = find_links(docs)
    groups = sorted(sorted(d["id"] for d in c["documents"]) for c in result["cases"])
    assert groups == [[1, 2], [3, 4]]
    weak = result["weak_links_between_cases"]
    assert [(e["from"], e["to"], e["reason"]) for e in weak] == [(1, 3, "capitolo di bilancio 1900 in comune")]


def test_year_mismatch_and_missing_year():
    docs = [doc(1, "council_deliberations", "5", "10/01/2025"),
            doc(2, "determinations", "8", "10/01/2026", "vista la delibera di Consiglio Comunale n. 5 del 12.03.2026"),
            doc(3, "determinations", "9", "10/01/2026", "vista la delibera di Consiglio Comunale n. 5")]
    result = find_links(docs)
    assert result["cases"] == []
    assert [(e["from"], e["to"], e["reason"]) for e in result["weak_links_between_cases"]] == [
        (3, 1, "riferimento senza anno")]
    assert [(m["number"], m["year"], m["cited_by"]) for m in result["cited_but_missing"]] == [("5", "2026", [2])]


def test_general_acts_do_not_merge_cases():
    budget = "la delibera di C.C. n. 7 del 20/03/2026 con la quale è stato approvato il Bilancio di previsione;"
    docs = [doc(1, "council_deliberations", "7", "20/03/2026", "Bilancio di previsione 2026/2028"),
            doc(2, "determinations", "100", "01/04/2026", budget),
            doc(3, "determinations", "200", "01/05/2026", budget)]
    result = find_links(docs)
    assert result["cases"] == []
    assert len(result["unlinked"]) == 3
    assert all(e["strength"] == "debole" for e in result["weak_links_between_cases"])


def test_self_citation_is_not_missing():
    docs = [doc(1, "council_deliberations", "47", "22/09/2026", "copia della deliberazione di Consiglio Comunale n. 47 del 22.09.2026"),
            doc(2, "determinations", "3", "01/01/2026")]
    assert find_links(docs)["cited_but_missing"] == []


# Caso reale: esproprio per la scuola dell'infanzia, debito fuori bilancio da sentenza n. 780/2026.
REAL = [
    (1, "council_deliberations", "47", "22/09/2026", "cc-47-2026.txt"),
    (2, "determinations", "1345", "29/09/2026", "determina-1345-2026.txt"),
    (3, "liquidations", "1724", "01/10/2026", "liquidazione-1724-2026.txt"),
    (4, "determinations", "1076", "28/07/2026", "determina-1076-2026.txt"),
]


def real_documents():
    return [doc(i, c, n, d, (FIXTURES / f).read_text(encoding="utf-8")) for i, c, n, d, f in REAL]


def test_real_esproprio_case():
    docs = real_documents() + [doc(5, "council_deliberations", "7", "20/03/2026", "Bilancio di previsione 2026/2028"),
                               doc(6, "determinations", "1873", "10/12/2026", "SERVIZIO DI PULIZIA CIG BC29A22AEB")]
    result = find_links(docs)
    [case] = result["cases"]
    assert sorted(d["id"] for d in case["documents"]) == [1, 2, 3, 4]
    strong = {(e["from"], e["to"]) for e in case["links"] if e["strength"] == "forte"}
    # la determina d'impegno cita la delibera; la liquidazione cita delibera e determina; tutti citano lo svincolo 1076
    assert {(2, 1), (3, 1), (3, 2), (1, 4), (2, 4), (3, 4)} <= strong
    assert any("1345/RG" in e["evidence"] for e in case["links"] if (e["from"], e["to"]) == (3, 2))
    assert {d["id"] for d in result["unlinked"]} == {5, 6}
    # il bilancio è citato da tutti ma resta un legame debole
    assert {e["to"] for e in result["weak_links_between_cases"]} == {5}
    missing = {(tuple(m["categories"]), m["number"], m["year"]): m["cited_by"] for m in result["cited_but_missing"]}
    assert missing[(("executive_deliberations",), "292", "2024")] == [1, 2, 3]
    assert (("determinations",), "1522", "2024") in missing
    assert result["general_references_omitted"] > 0


def test_real_texts_keep_references_readable():
    """Il testo estratto dai PDF conserva tipo, numero e data dei riferimenti."""
    found = {(tuple(sorted(r["categories"])), r["number"], r["year"])
             for d in real_documents() for r in references(d["text"])}
    assert {(("determinations",), "1345", "2026"), (("determinations",), "1076", "2026"),
            (("council_deliberations",), "47", "2026"), (("executive_deliberations",), "292", "2024")} <= found
