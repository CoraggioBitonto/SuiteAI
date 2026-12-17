import json
from pathlib import Path
from datetime import datetime
from dataclasses import asdict
from suiteai_mcp.bitonto import BitontoSource, download_text, pdf_text

root = Path('.suiteai-data/review-50')
root.mkdir(parents=True, exist_ok=True)
source = BitontoSource()
docs = [d for c in ('determinations', 'executive_deliberations', 'council_deliberations') for d in source.discover(c, 50)]
docs.sort(key=lambda d: datetime.strptime(d.act_date, '%d/%m/%Y'), reverse=True)
rows = []
for d in docs[:50]:
    row = asdict(d)
    stem = f'{d.category}-{d.act_number}'
    try:
        content, _ = download_text(d.url)
        text = pdf_text(content)
        (root / (stem + '.pdf')).write_bytes(content)
        (root / (stem + '.txt')).write_text(text)
        row['text_file'] = str(root / (stem + '.txt'))
        row['chars'] = len(text)
    except Exception as exc:
        row['error'] = str(exc)
    rows.append(row)
(root / 'manifest.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2))
print(json.dumps([{k:v for k,v in r.items() if k in ('act_number','category','subject','chars','error')} for r in rows], ensure_ascii=False))
