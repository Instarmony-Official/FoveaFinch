"""Build a network-free portable grammar preview, never mislabeled as a model run."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent
p=(ROOT/'index.html').read_text(encoding='utf8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'style.css').read_text(encoding='utf8')+'</style>')
p=re.sub(r'<script src="(world.js|agent.js|app.js)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text(encoding='utf8')+'</script>',p)
p=p.replace('<option value="model">本地语言模型 · 需要服务</option>','<option value="model" disabled>便携预览仅规则；完整仓库可运行本地模型</option>')
o=ROOT/'release';o.mkdir(exist_ok=True);(o/'FoveaFinch-preview.html').write_text(p,encoding='utf8');print(o/'FoveaFinch-preview.html')
