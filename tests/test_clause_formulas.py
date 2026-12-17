"""Operative-clause formulas observed in real Bitonto determinations (December 2026).

Each case is the opening of a real clause, cut at 400 characters; the id is the act number.
Expected types come from reading the clause, not from extractor output.
"""
import pytest
from suiteai_mcp.analysis import analyze, beneficiary, clause_kind


CASES = [
    ('1939', 'award',
     'Dare esecuzione alle seguenti attività professionali, tramite l’ing. Nicola Modugno come di seguito elencate: a) rinnovo SCIA antincendio presso il comando dei vigili del Fuoco per n. 2 attività al teatro comunale “Tommaso Traetta” (compenso netto di € 1.035,00); b) connessione impianto fotovoltaico per l’immobile comunale in via Gen. Planelli (compenso netto di € 1.350,00); c) redazione SCIA anti'),
    ('1818', 'award',
     'APPROVARE, l’affidamento diretto ai sensi dell’art. 50 comma 1 lett. b del D.Lgs. n.36/2023, per la gestione e l’esecuzione del servizio di “Supporto didattico specialistico pomeridiano, finalizzato al recupero, approfondimento ed ampliamento di conoscenze e abilità delle discipline scolastiche, rivolto a minori con bisogni educativi speciali.”, attraverso la piattaforma telematica Empulia, con re'),
    ('1945', 'award',
     'Affidare, ai sensi dell’art. 50, comma 1, lett. b) del D.Lgs. 31/03/2023 – n. 36, l’esecuzione delle prestazioni riportate in premessa, alla Soc. Coop. Soc. “IL SALICE” corrente a Bitonto in Via S.S. Palo/Bitonto Km 3+20, P.IVA 07923520725, per l’importo di € 2.300,00 + IVA 22% pari a € 506,00, per un totale complessivo di € 2.806,00;'),
    ('1793', 'award',
     '- AFFIDARE alla ditta KEYOFFICE s.r.l. l’acquisto di n. 3 listini “prezzi informativi dell’edilizia per il prezzo complessivo di € 165,00 (IVA esente);'),
    ('1942', 'extension',
     'di ESERCITARE, ai sensi e per gli effetti dell’art. 106, comma 11, del D.Lgs. n. 50/2016, l’opzione di proroga contrattuale espressamente prevista dagli atti della procedura di gara originaria, e in particolare dall’art. 3.2 del Disciplinare di gara, relativa al servizio assicurativo di Responsabilità Civile verso Terzi e Prestatori di Lavoro (RCT/O), affidato alla compagnia assicurativa LLOYD’S I'),
    ('1911', 'extension',
     'PROCEDERE al rinnovo per 6 (sei) mesi del contratto di noleggio di 7 apparecchiature multifunzione Xerox AltaLink B8170, installate in data 20-12-2021 negli uffici sopra indicati, ora come meglio specificati: - n. 5 (cinque) apparecchiature multifunzione fascia B (60.000 copie trimestrali) presso: o Servizio Informatico – Organizzazione e Partecipazione attiva (già Servizio Organizzazione) – Uffic'),
    ('1900', 'extension',
     'PROROGARE tecnicamente, ai sensi dell’art. 120, comma 11, del D.Lgs. 36/2023 e dell’art. 6 (ovvero art. 16) del Capitolato Prestazionale, in conformità al parere favorevole del Collegio prot. del 11/12/2026 allegato quale parte integrante e sostanziale del presente atto, il contratto per il servizio di manutenzione degli impianti elevatori comunali per il tempo strettamente necessario alla conclus'),
    ('1897', 'extension',
     'AUTORIZZARE la proroga per l’ultimazione dei lavori di ulteriori 10 giorni, fissando la nuova scadenza al 28/12/2026, ritenuta congrua e motivata dalla Direzione Lavori;'),
    ('1940', 'future_liquidation',
     'di PROCEDERE alla liquidazione della spesa previa presentazione di regolare fattura e accertamento della regolarità delle prestazioni effettuate e con pagamento sul conto dedicato per l’appalto in oggetto, come comunicato dalla ditta appaltatrice, nel rispetto della legge n. 136/2010 sulla tracciabilità dei flussi finanziari;'),
    ('1936', 'future_liquidation',
     'di provvedere successivamente, alla liquidazione di quanto spettante con separato provvedimento dopo il resoconto delle sedute e prestazioni svolte dal Nucleo di Valutazione nell’anno 2026;'),
    ('1920', 'future_liquidation',
     'PROVVEDERE, con provvedimento separato alla liquidazione dell’importo spettante, su presentazione di regolare fattura;'),
    ('1923', 'future_liquidation',
     'DEMANDARE a successivo atto la liquidazione della spesa relativa alle somme sopra impegnate;'),
    ('1816', 'future_liquidation',
     'RISERVARE la liquidazione a titolo di rimborso delle somme anticipate per la missione in favore dell’Avv. Franco Mercutello all’esito della relativa trasferta e nei limiti delle spese effettivamente sostenute, rendicontate e documentate. * L’ISTRUTTORE PROPONENTE Dott.ssa Luisa Terribile Il Responsabile del Servizio ANNAMARIA SERRIPIERRI'),
    ('1790', 'future_liquidation',
     'Corrispondere alle predette Associazioni il contributo, con separato provvedimento, previa presentazione del rendiconto delle spese sostenute. /ala Il Responsabile del Servizio Michele Perrulli'),
    ('1941', 'future_liquidation',
     'RISERVARSI la liquidazione con separato atto a seguito collaudo e presentazione relativa fattura;'),
    ('1793', 'future_liquidation',
     '- RISERVARSI con successivo provvedimento la liquidazione alla ditta a seguito emissione di fattura;'),
    ('1828', 'liquidation',
     'LIQUIDARE l’importo per l’attività incentivante di cui all’art. 45, comma 3, del D. Lgs. 36/2023 al Responsabile del Servizio Informatico – Organizzazione e Partecipazione attiva, quale Responsabile Unico del Progetto come riportato nel prospetto allegato A) al presente provvedimento;'),
    ('1843', 'liquidation',
     'LIQUIDARE l’importo di € 15.882,25 per l’attività incentivante di cui all’art. 113, comma 2 del D. Lgs. 50/2016 al Responsabile del Servizio LL. PP. come riportato nel prospetto allegato A) al provvedimento n. 77/RG del 25/01/2024 e al presente provvedimento;'),
    ('1936', 'commitment',
     'per i motivi di cui in narrativa, che si intendono integralmente riportati, di assumere l’impegno di spesa di €. 4.000,00 (prenotazione n. 16815/2026) con imputazione nel modo seguente, sul Bilancio di previsione finanziario 2026/2028 – Esercizio 2026: Mis Prg Tit Mac Capitolo Descrizione P.Fin. (IV liv.) 1 10 1 3 306 INDENNITA’ COMPONENTI O.I.V. U.1.03.02.99.000 Creditore Componente unico Nucleo '),
    ('1907', 'commitment',
     'ASSUMERE ai sensi dell’art. 183, c. 1, D. Lgs. 18.08.2000, n. 267, per la causale, la somma ed i creditori di cui in narrativa, l’impegno di spesa di complessivi € 815,15 con la seguente imputazione sul Bilancio Finanziario di Previsione 2026/2028: ESERCIZIO FINANZIARIO 2026 MISSIONE 1 PROGRAMMA 11 TITOLO 1 MACROAGGREGATO 3 CAPITOLO 810 SIOPE 1331 CIG --- CUP --- DESCRIZIONE Spese per liti, arbitr'),
    ('1793', 'commitment',
     '- ASSUMERE l’impegno di spesa di € 165,00 per la causale in narrativa specificata sul Bilancio previsionale triennale 2026/2028, annualità 2026, come di seguito specificato: Eserc. Finanz. 2026 Cap./Mac. 641 - 03 Descrizione Acquisto ed abbonamenti a giornali, riviste e pubblicazioni Miss./Progr. 01 - 06 PdC finanz. Spesa non ricorr. Centro di costo Compet. Econ. SIOPE 1311 CIG BE182EC1FF CUP Cred'),
    ('1840', 'commitment',
     'SOTTOIMPEGNARE in favore delle UDO secondo quanto indicato nella sopra citata tabella, la somma pari a € 71.650,00 sul capitolo di spesa n. 12071.03.032419 – UTILIZZO TRASFERIMENTO REGIONALE -FGSA-PIANO SOCIALE DI ZONA 2026-2028-VEDI CAP. VEDI CAP E. 51904, anno 2026;'),
    ('1922', 'commitment',
     'SUB-IMPEGNARE - ai sensi dell’art. 183, comma 1, del D. Lgs. n. 267/2000 e del principio contabile applicato all. 4/2 al D. Lgs. n. 118/2011 – la spesa di € 93.075,62, in favore del costituendo RTP AP&P s.r.l. - Proponti s.r.l., sul bilancio di previsione finanziario 2026/2028, CAP 51167, a valere sul suddetto impegno, come segue: Eserc. Finanz. 2026 Cap./ Mac. 51167/02 Descrizione MANUTENZIONE E '),
    ('1852', 'booking',
     'Prenotare, ai sensi dell’articolo 183, comma 2, lett. c) le seguenti somme relative al contratto di somministrazione oggetto del presente provvedimento, per l’anno 2027, salvo conguaglio: SERVIZIO MISSIONE PROGRAMMA TITOLO MACROAG- GREGATO CAPITOLO IMPORTO Ragioneria 1 3 1 3 366 € 5.000,00 Patrimonio 1 5 1 3 521 € 25.000,00 Scuole dell’infanzia 4 1 1 3 32149 € 15.000,00 Scuole secondarie di 1° gra'),
    ('1847', 'booking',
     'PRENOTARE l’importo complessivo di € 55.000,00 per l’esecuzione dei lavori sul capitolo di parte spesa 04022.02.008560 del bilancio di previsione finanziario 2026/2028, annualità 2026;'),
    ('1913', 'allocation',
     'IMPUTARE la somma di € 166.530,00 nel seguente modo: Importo Codice impegno Determina impegno 13.349,97 104611 1021/75 del04-09-2025 27.636,00 95314 151/10 del 14-02-2023 74.119,20 96354 513/28 dell’08-05-2023 23.130,00 94357 1496/70 del 13-12-2022 28.294,83 94288 1478/62 del 10-12-2022'),
    ('1884', 'allocation',
     'DI IMPUTARE complessivi € 4.760,00 (IVA inclusa) sul Capitolo n. 1560, denominato "Iniziative ed attività culturali diverse" – Missione 5, Programma 2, Titolo 1, Macroaggregato 3 – Esercizio 2026 (prenotazione n. 18704/2026) nell’ambito della dotazione finanziaria destinata con D.G.C. n. 265 del 30/11/2026;'),
    ('1939', 'allocation',
     'Fronteggiare la spesa di complessivi € 9.877,61 indotta dal presente provvedimento sul Bilancio previsionale triennale 2026/2028, come di seguito riportato: a) quanto ad € 3.800,00 con le somme prenotate con provvedimento n. 1289/R.G. del 21/09/2026 Eserc. Finanz. 2026 Cap./Mac. 630 – 03 Descrizione Prestazioni professionali per studi di progettazione direzione lavori collaudi Miss./Progr. 01 - 06'),
    ('1842', 'allocation',
     'FRONTEGGIARE la spesa di complessivi € 546,14 - indotta dal presente provvedimento - per incentivo art. 45, comma 3, D. Lgs. 36/2023 sul bilancio di previsione finanziario 2026/2028, annualità 2026, con impegno assunto con provvedimento n. 1610/RG del 06/11/2026, come di seguito riportato: Eserc. Finanz. 2026 Cap./Mac. 31494 - 01 Descrizione Compenso accessorio anno 2025 uff. tecnico - vedi C.E. 5'),
    ('1803', 'decommitment',
     'DISIMPEGNARE la somma di € 866,25=, quale differenza tra l’importo impegnato (€ 104.270,25=), a favore di Metropolis Group Società Cooperativa Sociale (P.IVA'),
    ('1807', 'decommitment',
     'DISIMPEGNARE la somma di € 86,01=, quale differenza tra l’importo impegnato (€ 8.039,00=) a favore di EOS Società Cooperativa Sociale (P.IVA IT07104930727), (giusta impegno n. 108686 assunto con Determinazione n. 1162 del 25/08/2026, mediante imputazione alla Missione 12 – Programma 1 Titolo 1 – Macroaggregato 3 – P. Fin. U.1.03.02.15000 – Cpt Piano Fin. B10 “Contratti di servizio di assistenza so'),
    ('1853', 'revenue_assessment',
     'di accertare in entrata l’importo di € 21.805,38 sul capitolo 30500.02.051171 - Rimborso somme per personale comandato c/o altri enti e/o in servizio presso questo ente del bilancio di previsione finanziario 2026/2028 nel seguente modo: • annualità 2026: € 1.532,28; • annualità 2027: € 20.273,10;'),
    ('1840', 'revenue_assessment',
     'ACCERTARE in entrata la somma di € 72.227,66 sul bilancio 2026/2028, sul capitolo di entrata n. 20101.02.051904 - TRASFERIMENTO REGIONALE -FGSA-PIANO SOCIALE DI ZONA 2026-2028- VEDI CAP. USCITA 32419, anno 2026;'),
    ('1809', 'revenue_assessment',
     'Accertare in entrata la somma complessiva di € 575,87= mediante imputazione al Tit 3 Tip 0100 Cat 02– P. Fin. E.3.01.02.01.000 – cap. 51391 “Compartecipazione utenti costo servizio trasporto centri riabilitativi” del bilancio di previsione finanziario 2026/2028, esercizio 2026, approvato con delibera di C.C. n. 7 del 20/03/2026. Il Funzionario proponente Dott.ssa Annamaria Santoruvo Il Responsabil'),
    ('1895', 'grant',
     'AMMETTERE alla fruizione del contributo i cittadini riportati nell’elenco, nella misura a fianco indicata;'),
    ('1779', 'grant',
     'AMMETTERE n. 7 richieste di contributo come da allegato di cui si omette la pubblicazione per motivi di privacy (All. A).'),
    ('1827', 'grant',
     'APPROVARE la graduatoria dei richiedenti il contributo, allegata al presente provvedimento quale parte integrante e sostanziale;'),
    ('1791', 'payment_authorization',
     'Autorizzare il Responsabile del Servizio Finanziario al versamento della somma di € 70.000,00 sul “Fondo Perseo Sirio” quale pensione complementare integrativa, a favore dei dipendenti, in base alla ripartizione elaborata da questo Servizio di Polizia Locale, come da tabella allegata alla presente determinazione. /ala Il Responsabile del Servizio Michele Perrulli'),
    ('1832', 'installment_plan',
     'di CONCEDERE, per le motivazioni esposte in premessa, al contribuente [identificato in allegato privacy] la rateizzazione dell’importo complessivamente dovuto pari a € 14.281,19, relativo all’annualità IMU 2021, comprensivo di imposta, sanzioni, interesse e spese di notifica, nel numero di 25 rate mensili con decorrenza dal mese di Dicembre 2026 e l’ultima rata nel mese di Dicembre 2028, secondo i'),
    ('1800', 'installment_plan',
     'di CONCEDERE al contribuente [meglio specificato in allegato privacy] la rateizzazione relativa al pagamento € 2.694,88 per gli anni d’imposta TARI 2018-2019-2020-2021-2022, nel numero di 12 rate mensili con decorrenza dal mese di Dicembre 2026 e l’ultima rata nel mese di Novembre 2027, come da seguente prospetto:'),
    ('1908', 'variation',
     'APPROVARE gli elaborati di perizia di variante dell’importo di € 5.865,99 oltre ad € 127,97 per oneri della sicurezza interferenziali, applicando pertanto alle lavorazioni il ribasso del 38,897 % offerto in sede di affidamento dalla CETIS s.r.l. – P. IVA 05945740727, il tutto oltre IVA al 22% per complessivi € 7.312,63;'),
    ('1897', 'variation',
     'APPROVARE per le motivazioni espresse in narrativa, la proposta di modifica contrattuale in corso d’opera ai sensi dell’art. 120, comma 1, lettera c), punto 2) del D.Lgs. 36/2023, sulla base della Perizia di Variante elaborata in data 11/12/2026 dal Direttore dei Lavori, ing. Carmine Schiavino, per complessivi lordi € 64.085,12, di cui € 63.478,77 per lavori soggetti al ribasso del 5% ed € 606,35 '),
    ('1918', 'budget_variation',
     'APPORTARE la variazione di PEG compensativa tra capitoli della stessa Missione e stesso Programma e correlati stanziamenti di spesa, in termini di competenza e di cassa, dell’esercizio di competenza, come indicato nel prospetto allegato quale parte integrante del presente provvedimento;'),
    ('1893', 'budget_variation',
     'di procedere, ai sensi dell’articolo 175, comma 5 quater, lettera a), del d. Lgs. 18 agosto 2000, n. 267, ad apportare le variazioni compensative al bilancio di previsione 2026/2028, per competenza e cassa, tra capitoli di spesa appartenenti alla medesima missione, programma e macroaggregato, stornando la somma di € 3.000,00 dal cap. 31071 Mis 3 Prog. 01 Tit 1 Mac 03 – esercizio 2026, per impingua'),
    ('1873', 'guarantee_release',
     'Svincolare la polizza fideiussoria n. 2295609 della Compagnia REVO Insurence S.p.A. - Agenzia NPM Flegrea-NA – emessa a Milano 29.06.2026, per l’importo di € 6.807,36, a garanzia del servizio in oggetto indicato prestato dalla ditta PIUSERVIZI s.r.l.s. da Napoli;'),
    ('1834', 'guarantee_release',
     'SVINCOLARE la polizza fideiussoria n. 28020043137 del 09/06/2022 contratta dalla ditta ISCOS Istituto Sindacale per la Cooperazione allo Sviluppo C.F. /P.IVA 97028820583 con sede in Via Giovanni Maria Lancisi 25, Roma, 00161, RM, e con la società Tokio Marine Europe S.A– emessa in data 09/06/2022, per l’importo di € 33.604,04;'),
    ('1939', None,
     'Dare atto che: - la spesa è esigibile nell’annualità in corso; - ai sensi e per gli effetti della legge 13/8/2010, n. 136 e s.m.i., art. 3, “Tracciabilità dei flussi finanziari”, la ditta ha indicato (e riportati all’art. 17 del contratto n. 2974/2019 di repertorio), gli estremi identificativi del conto corrente dedicato e le generalità e codice fiscale della persona delegata ad operare (art.3, c.'),
    ('1939', None,
     'Accertare, ai sensi e per gli effetti di cui all’articolo 183, comma 8, del D.Lgs. n. 267/2000, che il programma del conseguente pagamento è compatibile con il relativo stanziamento di cassa e con gli equilibri di bilancio;'),
    ('1939', None,
     'Approvare le premesse e la narrativa che precedono come parte integrante e sostanziale del presente provvedimento;'),
    ('1939', None,
     'Pubblicare il presente provvedimento sull’Albo Pretorio online del Comune di Bitonto - ================ IL RUP Geom. Cesare Sivo Il Responsabile del Servizio Dellorusso Paolo'),
    ('1942', None,
     'di TRASMETTERE il presente provvedimento alla compagnia assicurativa e al broker assicurativo dell’Ente per gli adempimenti di rispettiva competenza;'),
    ('1923', None,
     "ASSUMERE le premesse quale parte integrante e sostanziale per l'adozione del presente provvedimento;"),
    ('1915', None,
     'AUTORIZZARE la manomissione di suolo pubblico o di pubblico utilizzo in PALOMBAIO alla Via Casina di Dentro civ.83 per lavori di realizzazione derivazione trasversale di allacciamento idrico con tubazione in ghisa sferoidale del DN di mm 60 per una lunghezza di m.2,00 all’immobile censito in Catasto al Fg.99 P.lla 445 (ID 22107202 - Utenza: C. Somma), per quanto di competenza di questo Servizio LL'),
    ('1845', None,
     'PROCEDERE alla pubblicazione del presente provvedimento ai sensi dell’art. 29 del D.Lgs. 50/2017. Il Responsabile del Servizio Mercurio Nicola'),
    ('1849', None,
     'di riservarsi la facoltà di sottoporre il candidato individuato a seguito della procedura di mobilità di cui trattasi, ad accertamenti preventivi presso il medico competente, di cui al D.Lgs. n. 81/2008;'),
    ('1892', None,
     'DI AMMETTERE al tavolo di coprogettazione l’ATS, per lo svolgimento in comune delle attività di cui all’Avviso Pubblico costituita dai seguenti Enti del Terzo Settore: ATS DENOMINAZIONE DELL’ENTE VALUTAZIONE Ente (CAPOFILA) ULIXES Società Cooperativa Sociale Partner 1 SINERGIA Cooperativa sociale Partner 2 ARGO PUGLIA AMMESSO 70/100'),
    ('1883', None,
     'NOMINARE la Commissione giudicatrice della procedura ad evidenza pubblica di cui trattasi, indicati in premessa, nella seguente composizione: • Dott. Kocou Hubert Degboe, Funzionario Assistente Sociale del Comune di Bitonto - Presidente; • Dott.ssa Rossella Lacetera, Funzionaria Socio-Assistenziale del Servizio Sociale Professionale del Comune di Bitonto - Componente; • Dott.ssa Ilaria Bocola – Fu'),
    ('1916', None,
     'di prendere atto: • delle risultanze finali redatte in data 14.12.2026 dalla Commissione esaminatrice, a conclusione di tutte le sedute della prova orale svolta da ciascun candidato presentatosi, come riportate nella narrativa del presente provvedimento; • che non risultano tra i candidati idonei soggetti beneficiari delle riserve di legge sviluppate dal citato interpello per: un posto per volonta'),
    ('1938', None,
     'BANDIRE direttamente e autonomamente, tramite piattaforma EmPulia, la procedura di gara per l’affidamento dei lavori relativi all’ ACCORDO QUADRO AI SENSI DELL’ART. 59 DEL D. LGS. 36/2023 AVENTE AD OGGETTO L’AFFIDAMENTO DI LAVORI DI MANUTENZIONE EDILE ED IMPIANTISTICA DI TIPO ECCEZIONALE NON PROGRAMMATA E “A CHIAMATA” AGLI IMMOBILI ADIBITI A SCUOLE PRIMARIE GESTITE DAL COMUNE DI BITONTO – PROGETTO'),
    ('1844', None,
     'AUTORIZZARE , per quanto di competenza di questo Servizio LL.PP., ai sensi degli Artt. 7-8-19-20- 21 del Regolamento Comunale e limitatamente agli aspetti tecnici delle opere e delle aree interessate dall’intervento ricadenti sulla viabilità pubblica o di pubblico utilizzo, il sig. Girolamo Coviello ad eseguire, a propria cura e spese, i “lavori di realizzazione rampa carrabile di accesso all’unit'),
]


@pytest.mark.parametrize('act,expected,clause', CASES, ids=[f"{c[0]}-{c[1]}" for c in CASES])
def test_clause_kind(act, expected, clause):
    assert clause_kind(clause) == expected


def doc(body):
    return dict(id=1, url='fixture', text='[pagina 3]\n \nD E T E R M I N A \n' + body)


def test_1939_execution_under_framework_agreement():
    result = analyze(doc(
        '1) \nApprovare le premesse e la narrativa che precedono.\n \n'
        '2) \nDare esecuzione alle seguenti attività professionali, tramite l’ing. Nicola Modugno come di seguito elencate: \n'
        'a) rinnovo SCIA antincendio (compenso netto di € 1.035,00); \nb) connessione impianto fotovoltaico (compenso netto di € 1.350,00); \n'
        '3) \nFronteggiare la spesa di complessivi € 9.877,61 indotta dal presente provvedimento sul Bilancio previsionale.\n'))
    award, allocation = result['operations']
    assert award['type'] == 'award' and award['beneficiary_candidate'] == 'Nicola Modugno'
    assert [(a['value'], a['role']) for a in award['amounts']] == [('1035.00', 'net'), ('1350.00', 'net')]
    assert allocation['type'] == 'allocation' and allocation['amounts'][0]['role'] == 'total'
    assert result['classification'] == 'no_liquidation_order_detected'


def test_deferred_payment_and_incentive_liquidation_are_distinguished():
    deferred = analyze(doc('1) DEMANDARE a successivo atto la liquidazione della spesa relativa alle somme sopra impegnate;\n'))
    assert deferred['classification'] == 'no_liquidation_order_detected'
    order = analyze(doc('1) LIQUIDARE l’importo di € 546,14 per l’attività incentivante di cui all’art. 45, comma 3 del D.Lgs. 36/2023;\n'))
    assert order['classification'] == 'liquidation_order'


@pytest.mark.parametrize('text,expected', [
    ('di PROCEDERE alla liquidazione della spesa previa presentazione di regolare fattura e con pagamento sul conto dedicato, come comunicato dalla ditta appaltatrice', None),
    ('DISIMPEGNARE la somma di € 866,25=, quale differenza tra l’importo impegnato (€ 104.270,25=), a favore di Metropolis Group Società Cooperativa Sociale (P.IVA 01234567890)', 'Metropolis Group Società Cooperativa Sociale'),
    ('Dare esecuzione alle seguenti attività professionali, tramite l’ing. Nicola Modugno come di seguito elencate:', 'Nicola Modugno'),
    ('AFFIDARE, tramite Ordine Diretto sul MEPA, alla ditta Linea Ufficio, via Matteotti145, Bitonto (BA)', 'Linea Ufficio'),
])
def test_beneficiary(text, expected):
    assert beneficiary(text, text) == expected


@pytest.mark.parametrize('act,text,expected', [
    ('1913', 'RISERVARSI di liquidare e pagare alla ditta le somme dovute, a presentazione delle relative fatture', None),
    ('1911', 'RISERVARSI di liquidare alla ditta ITD Solutions S.p.A. con separate determinazioni all’atto della ricezione di fatture', 'ITD Solutions S.p.A.'),
    ('1793', '- AFFIDARE alla ditta KEYOFFICE s.r.l. l’acquisto di n. 3 listini “prezzi informativi dell’edilizia”', 'KEYOFFICE s.r.l.'),
    ('1793', '- RISERVARSI con successivo provvedimento la liquidazione alla ditta a seguito emissione di fattura;', None),
    ('1784', 'RISERVARSI di liquidare in favore del beneficiario del presente atto.', None),
    ('1922', 'SUB-IMPEGNARE in favore del costituendo RTP AP&P s.r.l. - Proponti s.r.l., la somma di € 93.075,62', 'RTP AP&P s.r.l. - Proponti s.r.l.'),
    ('1894', 'IMPEGNARE la somma di € 1.000,00 in favore della ditta CISAXA scarl per il citato servizio', 'CISAXA scarl'),
    ('1806', 'DISIMPEGNARE la somma di € 945,00=, a favore della Cooperativa Sociale “La Pietra Angolare” di Francavilla Fontana (BR)', 'Cooperativa Sociale “La Pietra Angolare” di Francavilla Fontana (BR)'),
])
def test_beneficiary_is_a_name_not_a_phrase(act, text, expected):
    assert beneficiary(text, text) == expected


def test_1832_installment_total_is_not_vat():
    # "privacy" contains the letters "iva": the VAT rule must match the word IVA only.
    result = analyze(doc('1) di CONCEDERE al contribuente [identificato in allegato privacy] la rateizzazione '
                         'dell’importo complessivamente dovuto pari a € 14.281,19, relativo all’annualità IMU 2021;\n'))
    (operation,) = result['operations']
    assert operation['type'] == 'installment_plan'
    assert [(a['value'], a['role']) for a in operation['amounts']] == [('14281.19', 'total')]


def test_1928_amount_including_vat_is_a_total():
    result = analyze(doc('1) Impegnare la spesa complessiva di massima pari a € 3.000,00 IVA inclusa, '
                         'corrispondente ad obbligazione giuridicamente perfezionata;\n'))
    assert [(a['value'], a['role']) for a in result['operations'][0]['amounts']] == [('3000.00', 'total')]
