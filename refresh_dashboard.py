from pathlib import Path
import json
path=Path('site/index.html')
html=path.read_text()
start=html.index('<script id="dataset" type="application/json">')+len('<script id="dataset" type="application/json">')
data=json.load(open('outputs/report.json'))
path.write_text(html[:start]+json.dumps(data).replace('<',r'\u003c')+html[html.index('</script>',start):])
