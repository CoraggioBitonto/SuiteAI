"""Conservative, page-grounded extraction. Candidates require semantic review."""
import re


def passages(document):
    page = None
    for block in re.split(r'(\[pagina \d+\])', document.get('text') or ''):
        marker = re.fullmatch(r'\[pagina (\d+)\]', block)
        if marker:
            page = int(marker[1])
        else:
            for paragraph in re.split(r'\n\s*\n', block):
                text = ' '.join(paragraph.split())
                if text:
                    yield {'page': page, 'quote': text, 'url': document['url'], 'document_id': document['id']}


def legacy_analyze(document):
    evidence = list(passages(document))
    operations = []
    for item in evidence:
        text = item['quote']
        if not re.search(r'\b(affidare|aggiudicare|liquidare|impegnare|prorogare)\b', text, re.I):
            continue
        future = bool(re.search(r'riservarsi|successivo atto|separato atto|previa presentazione', text, re.I))
        kind = 'other'
        for word, label in [('affidare','award'),('aggiudicare','award'),('prorogare','extension'),('liquidare','liquidation'),('impegnare','commitment')]:
            if re.search(r'\b'+word+r'\b', text, re.I):
                kind = label
                break
        if kind == 'liquidation' and future:
            kind = 'future_liquidation'
        amounts = [{'value': m[1].replace('.', '').replace(',', '.'), 'currency': 'EUR',
                    'context': text[max(0,m.start()-80):m.end()+100], 'tax_basis': 'review_required'}
                   for m in re.finditer(r'(?:€|euro)\s*([\d.]+,\d{2})', text, re.I)]
        beneficiary = re.search(r'(?:in favore (?:di|della|del)|alla ditta|alla cooperativa|all.arch\.|all.appaltatore originario)\s+(.+?)(?=,|\s+(?:per|con sede|P\.?I\.?VA|C\.?F\.?))', text, re.I)
        operations.append({'type': kind, 'beneficiary_candidate': beneficiary[1] if beneficiary else None,
                           'amounts': amounts, 'evidence': item, 'review_required': True})
    reasons = [p for p in evidence if re.search(r'congruit|congruo|esperienz|indisponibil|urgenza|motivare la scelta|ritenuto|necessità', p['quote'], re.I)]
    types = {o['type'] for o in operations}
    return {'document_id': document['id'], 'url': document['url'], 'operations': operations,
            'classification': 'liquidation_candidate' if 'liquidation' in types else 'not_confirmed_liquidation',
            'motivation_candidates': reasons, 'review_required': True,
            'warning': 'Rule-based candidates; amounts are not summed and beneficiary links need review.'}


def operative_clauses(document):
    raw = document.get('text') or ''
    heading = re.search(r'(?im)^\s*D\s*E\s*T\s*E\s*R\s*M\s*I\s*N\s*A\s*$', raw)
    if not heading:
        return []
    start = heading.end()
    boundaries = list(re.finditer(r'(?m)^\s*\d+[.)]\s+', raw[start:]))
    result = []
    for i, match in enumerate(boundaries):
        a = start + match.end()
        b = start + boundaries[i+1].start() if i+1 < len(boundaries) else len(raw)
        chunk = raw[a:b]
        pages = re.findall(r'\[pagina (\d+)\]', raw[:a])
        quote = ' '.join(re.sub(r'\[pagina \d+\]', '', chunk).split())
        result.append({'page': int(pages[-1]) if pages else None,
                       'quote': quote, 'url': document['url'], 'document_id': document['id']})
    return result


def beneficiary(text, full_text):
    if re.match(r'^Alla\s+', text, re.I):
        return re.split(r',\s*C\.?F|,\s*CIG', re.sub(r'^Alla\s+', '', text, flags=re.I), maxsplit=1, flags=re.I)[0].strip()
    if text.startswith('Al Raggruppamento Temporaneo'):
        return re.sub(r'\([^)]*\)', '', text.split(', CIG')[0]).strip()
    patterns = [
        r'(?:in|a) favore (?:della ditta|dell.operatore economico|della società|della compagnia assicurativa|della|del|di)\s+',
        r'(?<![a-zà-ù])(?:alla|all[’\'])\s*(?:ditta|cooperativa|società|compagnia assicurativa|appaltatore originario|operatore economico)\s+',
        r'alla\s+Soc\.\s*Coop\.\s*Soc\.\s*',
        r'all[’\']Arch\.\s*', r'tramite (?:l[’\'](?:ing|arch|avv|geom)\.|il dott\.|la dott\.ssa)\s*',
    ]
    for pattern in patterns:
        for m in re.finditer(pattern, text, re.I):
            tail = text[m.end():]
            name = re.split(r',|:|\s+\(?(?:con\s+(?:sede|studio)|corrente|come\s+di\s+seguito|per\s+(?:un|l[’\']|€)|al prezzo|le attività|P\.?\s*IVA|P\.I\.|C\.F\.|con\s+separat|all[’\']atto|a seguito|previa|–|—)', tail, maxsplit=1, flags=re.I)[0].strip(' ;(')
            # A lowercase article after the name opens the object of the clause ("KEYOFFICE s.r.l. l’acquisto").
            name = re.split(r'\s+(?:per\s+)?(?:l[’\']|il\s|lo\s|la\s|le\s|gli\s|i\s)', name, maxsplit=1)[0].strip(' ;(')
            name = re.sub(r'^costituend[oa]\s+', '', name or '')
            # Real names start with a capital, a digit or a quote; "le somme dovute" or "beneficiario del" do not.
            if not re.match(r'["“”«\'\dA-ZÀ-Ý]', name or ''):
                continue
            if name and len(name) < 150 and not re.match(r'(suddet|predett|affidatari|aggiudicatari|appaltatric|stessa)', name, re.I):
                return name.strip(' -')
    # Resolve explicit local references only using a named preceding operator.
    if re.search(r'suddetto raggruppamento', text, re.I):
        names = re.findall(r'costituendo RTP\s+([^;\n]{1,150}?)(?=\s+accettando|\s*[,;])', full_text, re.I)
        for name in names:
            if re.search(r's\.r\.l\.', name, re.I):
                return name.strip()
    if re.search(r'suddetta società di ingegneria', text, re.I):
        m = re.search(r'operatore economico\s+(.+?s\.r\.l\.)', full_text, re.I)
        if m:
            return m[1]
    return None


def monetary_values(text):
    result = []
    for m in re.finditer(r'(?:€|euro)\s*(\d+(?:[. ]\d{3})*,\d{2})', text, re.I):
        before, after = text[max(0,m.start()-100):m.start()], text[m.end():m.end()+90]
        role = 'unassigned'
        if re.search(r'(?:totale complessivo|complessivi|somma complessiva|importo complessivo)\s*(?:di\s*)?$', before, re.I):
            role = 'total'
        if re.search(r'(?:oltre\s+(?:ad?\s*)?|per\s+)(?:l[’\'])?(?:I\.?V\.?A\.?|cassa|contributo)', before[-65:], re.I) or re.match(r'\s*per\s+(?:I\.?V\.?A|Cassa)', after, re.I):
            role = 'vat' if re.search(r'I\.?V\.?A', before[-65:]+after[:15], re.I) else 'pension'
        if re.search(r'(?:pari a|misura del).*$', before[-55:], re.I) and re.search(r'\bI\.?V\.?A\b', before[-70:], re.I):
            role = 'vat'
        if re.search(r'(?:netto contrattuale|importo netto|compenso netto|prezzo offerto|importo a corpo|importo aggiuntivo netto)\s*(?:di\s*)?$', before, re.I):
            role = 'net'
        if re.match(r'\s*,?\s*(?:oltre|IVA.*esclusa)', after, re.I):
            role = 'net'
        if re.match(r'\s*\+\s*IVA', after, re.I):
            role = 'net'
        if re.search(r'Previdenza.*(?:pari ad?|di)\s*$', before, re.I):
            role = 'pension'
        if re.search(r'(?:totale(?: complessivo)?|complessivi|somma complessiva|importo complessivo|complessivamente dovuto pari a)\s*(?:di\s*)?$', before, re.I):
            role = 'total'
        if re.match(r'\s*,?\s*\(?\s*(?:IVA|I\.V\.A\.)\s+(?:inclusa|compresa)', after, re.I):
            role = 'total'
        if re.match(r'\s*,?\s*IVA esente', after, re.I):
            role = 'exempt_component'
        if re.search(r'importo annuale\s+di\s*$', before, re.I):
            role = 'annual_net'
        elif re.match(r'\s*,?\s*(?:IVA(?:\s+22%)? esclusa|oltre)', after, re.I):
            role = 'net'
        if re.search(r'(?:euro|€).*$', before, re.I) and re.search(r'a valere sul codice impegno', after, re.I):
            role = 'funding_allocation'
        if re.search(r'importo contrattuale netto complessivo in\s*$', before, re.I):
            role = 'revised_contract_net'
        if re.search(r'(?:quadro economico|stanziamento|base di affidamento)', before[-65:], re.I):
            role = 'budget'
        value = m[1].replace('.', '').replace(' ', '').replace(',', '.')
        result.append({'value': value, 'currency': 'EUR', 'role': role,
                       'context': before + m[0] + after, 'tax_basis': 'as_stated'})
    return result


# Opening of an operative clause: optional list marker, "per i motivi ..., " and "di".
_LEAD = r'^(?:[-–•]\s*)?(?:per\s+(?:i|le)\s+(?:motivi|ragioni|motivazioni)\b[^;]{0,160}?,\s*)?(?:di\s+)?'
_DEFERRED = r'separat[oa]\s+(?:atto|provvedimento)|successiv[oa]\s+(?:atto|provvedimento)|provvedimento separato|previa presentazione|a seguito (?:di )?(?:emissione|presentazione)|su presentazione|all[’\']esito|successivamente'

# (verb pattern at the start of the clause, operation type, extra condition on the clause or None)
CLAUSE_RULES = [
    (r'affidare|aggiudicare', 'award', None),
    (r'dare\s+esecuzione\b', 'award', r'tramite|alla ditta|all[’\']operatore|in favore|a favore'),
    (r'approvare,?\s+l[’\']affidamento', 'award', None),
    (r'prorogare', 'extension', None),
    (r'esercitare\b', 'extension', r'opzione di proroga|proroga contrattuale|rinnovo'),
    (r'procedere\s+al\s+rinnovo', 'extension', None),
    (r'autorizzare\s+la\s+proroga', 'extension', None),
    (r'riservarsi|riservare', 'future_liquidation', r'liquid'),
    (r'demandare|rinviare', 'future_liquidation', r'liquidazion'),
    (r'procedere|provvedere', 'future_liquidation', r'liquidazion.*(?:' + _DEFERRED + ')|(?:' + _DEFERRED + ').*liquidazion'),
    (r'corrispondere', 'future_liquidation', _DEFERRED),
    (r'liquidare', 'liquidation', None),
    (r'(?:sub[- ]?|sotto)impegnare|impegnare', 'commitment', None),
    (r'assumere\b', 'commitment', r'impegno di spesa|l[’\']impegno'),
    (r'prenotare', 'booking', None),
    (r'imputare|fronteggiare', 'allocation', r'(?:€|euro)\s*\d'),
    (r'disimpegnare', 'decommitment', None),
    (r'accertare\s+in\s+entrata', 'revenue_assessment', None),
    (r'ammettere\b', 'grant', r'contribut'),
    (r'approvare\b', 'grant', r'graduatoria.{0,80}contribut'),
    (r'corrispondere', 'grant', r'contribut'),
    (r'autorizzare\b', 'payment_authorization', r'al versamento|al pagamento'),
    (r'concedere\b', 'installment_plan', r'rateizzazion'),
    (r'approvare\b', 'variation', r'perizia di variante|modifica contrattuale'),
    (r'svincolare\b', 'guarantee_release', r'polizza|fideiuss|cauzion'),
    (r'apportare|procedere|approvare', 'budget_variation', r'variazion\w*\s+(?:di\s+PEG|compensativ|di\s+bilancio|al\s+bilancio)|175,\s*comma\s*5'),
]


def clause_kind(text):
    """Classify an operative clause by its opening verb; None if it is not a financial operation."""
    for verb, kind, condition in CLAUSE_RULES:
        if re.match(_LEAD + r'(?:' + verb + r')', text, re.I) and (condition is None or re.search(condition, text, re.I)):
            if kind == 'liquidation' and re.search(_DEFERRED, text, re.I):
                return 'future_liquidation'
            return kind
    return None


def analyze(document):
    evidence = list(passages(document))
    clauses = operative_clauses(document)
    full_text = ' '.join((document.get('text') or '').split())
    operations = []
    expanded = []
    for item in clauses:
        parts = re.split(r'•\s*(?=Alla |Al Raggruppamento)', item['quote'])
        if len(parts) > 1 and re.match(r'(?:DI )?AFFIDARE', parts[0], re.I):
            for part in parts[1:]:
                expanded.append({**item, 'quote': part, 'parent_verb': 'affidare'})
        else:
            expanded.append(item)
    for item in expanded:
        text = item['quote']
        if 'parent_verb' in item:
            kind = 'award'
        else:
            kind = clause_kind(text)
            if kind is None:
                continue
        name = beneficiary(text, full_text)
        if not name and re.search(r'Al Raggruppamento Temporaneo', text, re.I):
            name = text[text.index('Raggruppamento Temporaneo'):].split(', CIG')[0]
        amounts = monetary_values(text)
        operations.append({'type':kind, 'beneficiary_candidate':name, 'amounts':amounts,
                           'evidence':item, 'review_required': name is None or any(a['role']=='unassigned' for a in amounts)})
    types = {o['type'] for o in operations}
    return {'document_id':document['id'], 'url':document['url'], 'operations':operations,
            'classification':('liquidation_order' if 'liquidation' in types else 'no_liquidation_order_detected') if clauses else 'unclassified_no_operative_section',
            'operative_section_found':bool(clauses),
            'motivation_candidates':[p for p in evidence if re.search(r'congruit|congruo|esperienz|indisponibil|urgenza|motivare la scelta|ritenuto|necessità',p['quote'],re.I)],
            'review_required':any(o['review_required'] for o in operations) or not clauses,
            'warning':'Orders are not evidence of payment. Unassigned amounts and unresolved beneficiaries require review.'}


def compare(minutes, act, query):
    if minutes['category'] != 'council_transcripts':
        raise ValueError('Statements must come from an indexed Verbale C. C. attachment')
    if not query.strip():
        raise ValueError('Specify an exact phrase or topic')
    statements = [p for p in passages(minutes) if query.casefold() in p['quote'].casefold()]
    matches = [p for p in passages(act) if query.casefold() in p['quote'].casefold()]
    return {'statements': statements, 'act_passages': matches, 'act_analysis': analyze(act),
            'verdict': 'requires_review' if statements and matches else 'insufficient_evidence',
            'speaker': None, 'warning': 'No automatic speaker attribution or contradiction verdict. Check dates, scope and context.'}
