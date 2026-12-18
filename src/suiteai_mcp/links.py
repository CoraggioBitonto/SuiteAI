"""Collegamenti tra atti: riferimenti espliciti e codici in comune.

Solo regole sul testo, nessuna somiglianza di oggetto. Legami forti (uniscono gli atti in un caso):
- un atto cita l'altro con tipo, numero e anno ("deliberazione di Giunta Comunale n. 292 del
  30.12.2024", "determinazione ... n. 1345/RG del 29.09.2026", "D.G.C. n. 45/2025");
- stesso CIG o stesso CUP.
Legami deboli (segnalati, non uniscono): stesso capitolo di bilancio, riferimenti senza anno,
riferimenti ad atti generali (bilancio, DUP, regolamenti) che quasi tutti gli atti citano.

Determine e liquidazioni hanno registri distinti (es. 2026: determina n. 1345 del 29/09,
liquidazione n. 1724 del 01/10): "determinazione n. X" cerca solo tra le determine.
"""
from __future__ import annotations

import re
from collections import defaultdict

COUNCIL, EXECUTIVE = "council_deliberations", "executive_deliberations"
DETERMINE, LIQUIDAZIONI = "determinations", "liquidations"

_STOP = r"(?:n\.|nr\.?|numero|prot|protocollo|decreto|sentenza|nota|art|artt|legge|regolamento|parere|verbale|ordinanza|contratto|rep|polizza)\b"
REF = re.compile(
    r"(?<![\w.])(?P<kind>deliberazione|delibera|D\.\s?[GC]\.\s?C\.|DGC|DCC|[CG]\.\s?C\.|determinazione|determina"
    r"|D\.\s?D\.|atto\s+di\s+liquidazione|liquidazione)(?!\w)"
    r"(?P<qual>(?:[\s,]+(?!" + _STOP + r")[\w’'.]+){0,12}?)"
    r"[\s,]*(?:n\.|nr\.?|numero|n°)\s*(?P<num>\d{1,5})(?!\d|[.,]\d)"
    r"(?:\s*/\s*(?:R\.?\s?G\.?\s?D?\.?|RGD|RG)(?![\w]))?"
    r"(?:\s*/\s*(?P<y1>(?:19|20)\d{2})(?!\d))?"
    r"(?!\s*/\s*[A-Za-z])"  # "deliberazione n. 27/SEZAUT/2019": altro registro (Corte dei conti)
    r"(?:\s+del(?:l')?\s+(?:\d{1,2}\s*[./-]\s*\d{1,2}\s*[./-]\s*(?P<y2>\d{4}|\d{2})(?!\d)|(?P<y3>(?:19|20)\d{2})(?!\d)))?",
    re.IGNORECASE,
)
CIG = re.compile(r"\bC\.?I\.?G\.?[\s:.n°]*([0-9A-Z]{10})\b")
CUP = re.compile(r"\bC\.?U\.?P\.?[\s:.n°]*([A-Z]\d{2}[A-Z]\d{11})\b")
CAPITOLO = re.compile(r"\bcap(?:itolo)?\.?\s*(?:n\.?\s*)?(\d{3,6}(?:[./]\d{1,3})?)\b", re.IGNORECASE)
_GENERAL_WORDS = (
    r"(?:bilancio|d\.?\s?u\.?\s?p\b|documento unico di programmazione|regolamento|p\.?\s?e\.?\s?g\.?\b|piano esecutivo"
    r"|programma triennale|rendiconto|assestamento|salvaguardia|piao|piano integrato|gdpr|protezione dei dati"
    r"|organizzazione degli uffici|statuto)"
)
# "... dichiarata immediatamente esecutiva, con la quale è stato approvato il Bilancio ..."
GENERAL_AFTER = re.compile(r"(?:con\s+(?:la|il)\s+qual[ei]|approvat|adottat|recante)[^;]{0,120}?" + _GENERAL_WORDS,
                           re.IGNORECASE)
# "Regolamento di Contabilità (C.C. n. 58 ...", "... protezione dei dati personali (deliberazione di C.C. n. 84"
GENERAL_BEFORE = re.compile(_GENERAL_WORDS + r"[^;]{0,100}?(?:\(\s*|approvat\w*\s+con(?:\s+atto\s+di)?\s*)$",
                            re.IGNORECASE)

NOTE = ("Collegamenti estratti automaticamente dal testo degli atti: indicano un riferimento, non un giudizio. "
        "Vanno verificati sugli atti originali.")


def _year(doc: dict) -> str | None:
    date = (doc.get("act_date") or "").strip()
    return date[-4:] if len(date) >= 4 and date[-4:].isdigit() else None


def _number(value) -> str:
    value = str(value or "").strip()
    return str(int(value)) if value.isdigit() else value


def _full_year(value: str | None) -> str | None:
    if not value:
        return None
    if len(value) == 2:
        return ("20" if int(value) < 50 else "19") + value
    return value


def _categories(kind: str, qualifier: str, after: str) -> set[str]:
    k = re.sub(r"[^a-z]", "", kind.lower())
    q = qualifier.lower()
    if k in ("dgc", "gc") or "giunta" in q or re.search(r"\bg\.\s?c\.", q):
        return {EXECUTIVE}
    if k in ("dcc", "cc") or "consiglio" in q or re.search(r"\bc\.\s?c\.", q):
        return {COUNCIL}
    if k.startswith("delib"):
        # "con deliberazione n. 47 del 22.09.2026 il Consiglio Comunale ..."
        a = after.lower()
        if "consiglio" in a and "giunta" not in a:
            return {COUNCIL}
        if "giunta" in a and "consiglio" not in a:
            return {EXECUTIVE}
        return {COUNCIL, EXECUTIVE}
    if "liquidazione" in k:
        return {LIQUIDAZIONI}
    return {DETERMINE}


def references(text: str) -> list[dict]:
    """Ogni atto citato nel testo, con il brano da cui viene."""
    found = []
    for m in REF.finditer(text or ""):
        after = text[m.end():m.end() + 60]
        clause = text[m.end():m.end() + 200].split(";")[0]
        before = text[max(0, m.start() - 160):m.start()]
        found.append({
            "categories": _categories(m.group("kind"), m.group("qual") or "", after),
            "number": _number(m.group("num")),
            "year": _full_year(m.group("y1") or m.group("y2") or m.group("y3")),
            "general": bool(GENERAL_AFTER.search(clause) or GENERAL_BEFORE.search(before)),
            "evidence": " ".join(text[max(0, m.start() - 80):m.end() + 80].split()),
        })
    return found


def find_links(documents: list[dict]) -> dict:
    """Casi di atti collegati, atti isolati e atti citati che non sono nell'elenco."""
    by_id = {d["id"]: d for d in documents}
    index = defaultdict(list)  # (categoria, numero) -> [(anno, id)]
    for d in documents:
        index[(d["category"], _number(d.get("act_number")))].append((_year(d), d["id"]))

    edges: dict[tuple, dict] = {}

    def add(a, b, strength, reason, evidence):
        key = (a, b, reason)
        if key not in edges or (edges[key]["strength"] == "debole" and strength == "forte"):
            edges[key] = {"from": a, "to": b, "strength": strength, "reason": reason, "evidence": evidence}

    missing: dict[tuple, dict] = {}
    general_omitted = 0
    for d in documents:
        text = "\n".join(filter(None, [d.get("subject"), d.get("text")]))
        for ref in references(text):
            targets = [doc_id for cat in ref["categories"]
                       for year, doc_id in index.get((cat, ref["number"]), [])
                       if doc_id != d["id"] and (ref["year"] is None or year == ref["year"])]
            for target in targets:
                if ref["general"]:
                    add(d["id"], target, "debole", "riferimento ad atto generale (bilancio, DUP, regolamenti)", ref["evidence"])
                elif ref["year"] is None:
                    add(d["id"], target, "debole", "riferimento senza anno", ref["evidence"])
                else:
                    add(d["id"], target, "forte", "riferimento esplicito", ref["evidence"])
            if targets or index.get((d["category"], ref["number"])) and d["category"] in ref["categories"] \
                    and _year(d) == ref["year"] and _number(d.get("act_number")) == ref["number"]:
                continue  # trovato, oppure l'atto cita se stesso
            if ref["general"]:
                general_omitted += 1
                continue
            key = (tuple(sorted(ref["categories"])), ref["number"], ref["year"])
            entry = missing.setdefault(key, {"categories": sorted(ref["categories"]), "number": ref["number"],
                                             "year": ref["year"], "cited_by": [], "evidence": ref["evidence"]})
            if d["id"] not in entry["cited_by"]:
                entry["cited_by"].append(d["id"])

    for label, pattern, strength in (("CIG", CIG, "forte"), ("CUP", CUP, "forte"),
                                     ("capitolo di bilancio", CAPITOLO, "debole")):
        holders = defaultdict(set)
        for d in documents:
            text = "\n".join(filter(None, [d.get("subject"), d.get("text")]))
            for code in set(pattern.findall(text)):
                holders[code].add(d["id"])
        for code, ids in holders.items():
            ids = sorted(ids)
            for a, b in zip(ids, ids[1:]):
                add(a, b, strength, f"{label} {code} in comune", None)

    # Solo i legami forti uniscono gli atti in un caso; quelli deboli restano segnalati.
    parent = {i: i for i in by_id}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    links = list(edges.values())
    for e in links:
        if e["strength"] == "forte":
            parent[root(e["from"])] = root(e["to"])
    groups = defaultdict(list)
    for i in by_id:
        groups[root(i)].append(i)

    def summary(i):
        d = by_id[i]
        return {k: d.get(k) for k in ("id", "category", "act_number", "act_date", "subject", "url")}

    cases, unlinked = [], []
    for ids in groups.values():
        if len(ids) == 1:
            unlinked.append(summary(ids[0]))
            continue
        members = set(ids)
        cases.append({"documents": [summary(i) for i in ids],
                      "links": [e for e in links if e["from"] in members and e["to"] in members]})
    weak_across = [e for e in links if e["strength"] == "debole" and root(e["from"]) != root(e["to"])]
    return {
        "cases": cases,
        "weak_links_between_cases": weak_across,
        "unlinked": unlinked,
        "cited_but_missing": list(missing.values()),
        "general_references_omitted": general_omitted,
        "note": NOTE,
    }
