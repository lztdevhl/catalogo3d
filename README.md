# Catálogo 3D · Alternativa Cochos Plásticos

Protótipo de landing page com os produtos em 3D: Protecocho (200 a 1000, com montagem passo a passo), Multicocho 200 e Hidramax 600. Os modelos são ilustrativos, feitos a partir das medidas, fotos e desenhos técnicos do site oficial.

## Deploy na Vercel

O site é estático: o `index.html` na raiz já traz os modelos 3D embutidos.

1. Na Vercel, **Add New → Project** e importe este repositório.
2. Framework Preset: **Other**. Build Command e Output Directory: deixe em branco.
3. Clique em **Deploy**.

## Estrutura

```
index.html            página final (gerada; é o que a Vercel publica)
src/template.html     código da página, sem os modelos
models/*.glb          modelos 3D de cada produto/tamanho
tools/build.py        gera o index.html a partir do template + modelos
tools/gen_*.py        geram os modelos 3D a partir das medidas
```

## Editar

- **Textos, cores e dados dos produtos:** edite `src/template.html` e rode `python3 tools/build.py`.
- **Modelos 3D:** precisam de Python com `trimesh`, `shapely`, `mapbox-earcut` e `Pillow`.

```bash
pip install trimesh shapely mapbox-earcut pillow
python3 tools/gen_protecocho.py models
python3 tools/gen_outros.py models
python3 tools/build.py
```

Para trocar um modelo por um arquivo da engenharia (CAD exportado em GLB), salve-o em `models/` com o mesmo nome (por exemplo `models/hidramax-600.glb`) e rode `tools/build.py`.

## Observações

- O 3D usa three.js e a AR usa o model-viewer, ambos carregados por CDN: a página precisa de internet.
- A realidade aumentada funciona no celular, abrindo a página direto no Chrome (Android) ou no Safari (iPhone).
