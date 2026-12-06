"""Empaqueta el mismo frontend compilado como vista previa HTML de solo lectura."""
from pathlib import Path
import re
root = Path(__file__).resolve().parent
entry = (root/'dist/index.html').read_text()
script = re.search(r'<script[^>]+src="([^"]+)"', entry).group(1)
style = re.search(r'<link[^>]+href="([^"]+\.css)"', entry).group(1)
js = (root/'dist'/script.lstrip('/')).read_text().replace('</script', '<\\/script')
css = (root/'dist'/style.lstrip('/')).read_text()
html = '''<!doctype html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'"><title>Sistema-Himatex · Vista previa</title><style>'''+css+'''</style></head><body><div id="root"></div><script>window.TEXTIL_PREVIEW = true;</script><script type="module">'''+js+'''</script></body></html>'''
path = root.parent/'Sistema-Himatex_Vista-previa.html'
path.write_text(html)
print(path)
