"""Monta o index.html final embutindo os modelos 3D (GLB em base64) no template.
Uso: python3 tools/build.py"""
import base64, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = open(os.path.join(ROOT, "src", "template.html"), encoding="utf-8").read()
tags = []
for f in sorted(glob.glob(os.path.join(ROOT, "models", "*.glb"))):
    name = os.path.basename(f)[:-4]
    data = base64.b64encode(open(f, "rb").read()).decode()
    tags.append(f'<script type="application/octet-stream" id="m-{name}">{data}</script>')
out = t.replace("<!--MODELS-->", "\n".join(tags))
open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(out)
print(f"index.html gerado ({len(out) / 1e6:.2f} MB, {len(tags)} modelos)")
