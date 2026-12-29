"""Build a network-free portable grammar preview; never present it as a model run."""

from pathlib import Path
import re

root = Path(__file__).resolve().parent
html = (root / "index.html").read_text(encoding="utf8")
html, n = re.subn(
    r'<link\s+rel="stylesheet"\s+href="style\.css"\s*/?>',
    lambda _: "<style>" + (root / "style.css").read_text(encoding="utf8") + "</style>",
    html,
)
assert n == 1
html, n = re.subn(
    r'<script src="(world\.js|agent\.js|app\.js)"></script>',
    lambda m: "<script>" + (root / m[1]).read_text(encoding="utf8") + "</script>",
    html,
)
assert n == 3
html = html.replace(
    '<option value="model">本地语言模型 · 需要服务</option>',
    '<option value="model" disabled>便携预览仅规则；完整仓库可运行本地模型</option>',
)
output = root / "release" / "FoveaFinch-preview.html"
output.parent.mkdir(exist_ok=True)
output.write_text(html, encoding="utf8")
print(output)
