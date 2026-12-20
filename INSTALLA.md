# Installare SuiteAI in Claude Desktop

SuiteAI permette a Claude di cercare e leggere gli atti pubblici del Comune di Bitonto
(delibere, determine, liquidazioni, verbali del Consiglio comunale) direttamente dalle fonti ufficiali.
Funziona sul vostro computer: gli atti scaricati restano in una cartella vostra.

Non serve installare Python né altri programmi: basta Claude Desktop.

## Cosa serve

- Un computer **Mac con chip Apple** (M1, M2, M3, M4...) oppure **Windows 10 o 11**. I Mac con processore Intel non sono supportati.
- L'app **Claude Desktop**, scaricabile da https://claude.ai/download, con il vostro account Claude.
- Connessione a internet (per scaricare gli atti dal sito del Comune).
- Qualche centinaio di MB liberi sul disco.

## 1. Scaricare il file giusto

Scaricate **un solo** file, quello adatto al vostro computer. Versione attuale: 0.1.7.

| Il vostro computer | Download diretto |
|---|---|
| Mac con chip Apple (M1, M2, M3, M4...) | [suiteai-0.1.7-macos-apple-silicon.mcpb](https://github.com/CoraggioBitonto/SuiteAI/releases/download/v0.1.7/suiteai-0.1.7-macos-apple-silicon.mcpb) (circa 71 MB) |
| Windows 10 o 11 | [suiteai-0.1.7-windows.mcpb](https://github.com/CoraggioBitonto/SuiteAI/releases/download/v0.1.7/suiteai-0.1.7-windows.mcpb) (circa 43 MB) |

Altri link utili:

- Ultima versione disponibile (se nel frattempo ne è uscita una più recente): https://github.com/CoraggioBitonto/SuiteAI/releases/latest
- Elenco di tutte le versioni: https://github.com/CoraggioBitonto/SuiteAI/releases
- Codice sorgente: https://github.com/CoraggioBitonto/SuiteAI

**Come capire che Mac avete:** menu Mela in alto a sinistra, "Informazioni su questo Mac".
Se c'è scritto "Chip Apple M..." prendete Apple Silicon; se c'è scritto "Processore Intel" il Mac non è supportato.

## Verificare il file

Ogni pacchetto è costruito da GitHub Actions direttamente dal codice di questo repository e porta una
firma di provenienza (attestazione GitHub, registrata in modo pubblico). Scaricate i file solo dalla
pagina delle Release di CoraggioBitonto/SuiteAI.

**Controllo semplice (impronta SHA-256).** Nella Release c'è il file `SHA256SUMS.txt` con l'impronta
di ogni pacchetto. Calcolate quella del file scaricato e confrontatela:

- Mac (app Terminale): `shasum -a 256 ~/Downloads/suiteai-0.1.7-macos-apple-silicon.mcpb`
- Windows (Prompt dei comandi): `certutil -hashfile %USERPROFILE%\Downloads\suiteai-0.1.7-windows.mcpb SHA256`

Le due sequenze di lettere e numeri devono essere identiche.

**Controllo completo (firma).** Con la riga di comando di GitHub (`gh`, https://cli.github.com) e un account GitHub:

    gh attestation verify suiteai-0.1.7-windows.mcpb --repo CoraggioBitonto/SuiteAI

Se il file è stato costruito da questo repository la risposta è "Verification succeeded".
Se il file è stato modificato, o viene da altrove, la verifica fallisce: non installatelo.

## 2. Installare

1. Aprite Claude Desktop.
2. Fate **doppio clic** sul file `.mcpb` scaricato (in alternativa trascinatelo dentro la finestra di Claude,
   oppure in Claude: Impostazioni, Estensioni, Impostazioni avanzate, "Installa estensione..." e scegliete il file).
3. Si apre una finestra con il nome "SuiteAI - Atti del Comune di Bitonto" e l'elenco degli strumenti.
   Premete **Installa**.
4. Vi viene chiesta la **Cartella dei dati**, dove finiranno i PDF degli atti scaricati.
   Potete sceglierne una con il pulsante oppure lasciare il campo vuoto: in quel caso SuiteAI
   usa `Documenti/SuiteAI`.
5. Controllate che l'estensione risulti **attiva** in Impostazioni, Estensioni.

## 3. Usarlo

Aprite una nuova chat in Claude Desktop. Dal pulsante **+** della chat, voce strumenti o connettori,
controllate che SuiteAI sia attivo. Poi chiedete normalmente, per esempio:

- "Con SuiteAI cerca le ultime determine sugli espropri."
- "Quali debiti fuori bilancio ha riconosciuto il Consiglio comunale nel 2026?"
- "Cosa emerge dal verbale del Consiglio comunale del 22 settembre 2026?"

La prima ricerca di un tipo di atti può richiedere qualche minuto, perché SuiteAI scarica gli atti dal sito
del Comune. Le volte successive è molto più veloce. Claude vi chiederà il permesso prima di usare
uno strumento: potete approvare volta per volta o sempre.

## Problemi frequenti

**Su Mac compare "impossibile aprire suiteai perché lo sviluppatore non può essere verificato".**
Aprite Impostazioni di Sistema, Privacy e sicurezza, scorrete in basso e premete "Apri comunque" accanto
al messaggio su suiteai. Poi in Claude Desktop disattivate e riattivate l'estensione.

**Su Windows compare un avviso di Windows Defender o SmartScreen.**
Il programma non è firmato digitalmente. Se l'avete scaricato dalla pagina Releases ufficiale del repository,
scegliete "Ulteriori informazioni" e poi "Esegui comunque".

**L'estensione risulta in errore o gli strumenti non compaiono.**
Chiudete del tutto Claude Desktop (anche dall'icona nella barra dei menu o nell'area di notifica) e riapritelo.
Se non basta, rimuovete l'estensione da Impostazioni, Estensioni e reinstallatela.

## Aggiornare

Quando esce una nuova versione, scaricate il nuovo file `.mcpb` da https://github.com/CoraggioBitonto/SuiteAI/releases/latest e fate doppio clic:
Claude Desktop sostituisce la versione precedente. Gli atti già scaricati restano nella cartella dei dati.

## Disinstallare

Claude Desktop, Impostazioni, Estensioni, SuiteAI, Rimuovi. La cartella dei dati non viene cancellata:
se volete, eliminatela voi (per esempio `Documenti/SuiteAI`).

## Riservatezza

SuiteAI si collega solo al sito ufficiale del Comune di Bitonto
(bitonto.trasparenza-valutazione-merito.it) per scaricare atti pubblici. Gli atti restano sul vostro computer.
Le domande e le risposte passano da Claude come in ogni altra chat.

---

## Per chi pubblica una nuova versione

1. Aggiornate il numero di versione e fate il push su `main`.
2. Create e pubblicate il tag: `git tag v0.1.0` e `git push origin v0.1.0`.
3. Il workflow "Release Claude Desktop extension" esegue i test, costruisce i pacchetti
   (Mac Apple Silicon e Windows), li prova e li allega a una nuova Release.

Per costruire un pacchetto in locale per il proprio computer:

    pip install -r requirements.txt pyinstaller
    npm install -g @anthropic-ai/mcpb
    python packaging/build_mcpb.py --version 0.1.0

Il file esce nella cartella `dist/`.


## Avvertenza

SuiteAI è fornito "così com'è", senza garanzie di alcun tipo, secondo la licenza MIT (file [LICENSE](LICENSE)).
I risultati sono estrazioni automatiche da atti pubblici del Comune di Bitonto: possono contenere errori
o omissioni e vanno sempre verificati sul documento originale. Non costituiscono accuse, pareri legali
né valutazioni su persone, enti o atti. Gli autori non rispondono dell'uso che se ne fa.
