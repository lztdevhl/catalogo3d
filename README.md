# Catálogo 3D · Alternativa Cochos Plásticos

Protótipo de landing page com os 17 produtos do site da Alternativa em 3D, com realidade aumentada e orçamento pelo WhatsApp. Os modelos são ilustrativos, feitos a partir das medidas, fotos e desenhos técnicos do site oficial.

| Linha | Produtos |
|---|---|
| Protecocho | Protecocho 200 (200 a 1000), Protecocho 250 (250 a 1000), Creep Feeding, Autoabastecimento |
| Hidramax | Hidramax 600, Hidramax 1300 |
| Multicocho | Multicocho 200, 200 Pé H, 250, Confinamento J e U (1 a 3 módulos) |
| Nutrisilo | Nutrisilo (tampa abre e fecha) |
| Suínos | Cocho Matriz (10, 20 e 42 L), Cocho Leitão, Bandejas, Piso Vazado, Portões |

Os Protecochos 200 e 250 têm montagem passo a passo em 3D. As medidas do Pé H e dos produtos de suínos sem cotas no site (Cocho Leitão, Bandejas, Piso Vazado e Portões) foram estimadas pelas fotos, e a página avisa isso.

## Deploy na Vercel

O site é estático: `index.html` na raiz e os modelos em `models/`.

1. Na Vercel, **Add New → Project** e importe este repositório.
2. Framework Preset: **Other**. Build Command e Output Directory: deixe em branco.
3. Clique em **Deploy**. A cada push na `main`, a Vercel publica de novo.

## Estrutura

```
index.html        a página (HTML, CSS e JS em um arquivo)
models/*.glb      um modelo 3D por produto e tamanho
tools/gen_*.py    scripts que geram os modelos a partir das medidas
```

## Editar

- **Textos, fichas técnicas e pontos de detalhe:** a lista `P` no fim do `index.html`, um bloco por produto.
- **Modelos 3D:** precisam de Python com `trimesh`, `shapely`, `mapbox-earcut` e `Pillow`.

```bash
pip install trimesh shapely mapbox-earcut pillow
python3 tools/gen_protecocho.py models
python3 tools/gen_outros.py models
python3 tools/gen_catalogo.py models            # todos
python3 tools/gen_catalogo.py models nutrisilo  # só um
```

Para trocar um modelo por um arquivo da engenharia (CAD exportado em GLB), salve-o em `models/` com o mesmo nome (por exemplo `models/hidramax-600.glb`). Mantenha os nomes das peças que a página usa: `C1`, `C2`, `C4` e `C5` na montagem do Protecocho, e `NS_tampa` na tampa do Nutrisilo.

## Observações

- O 3D usa three.js e a AR usa o model-viewer, carregados por CDN. A AR só carrega quando alguém toca no botão.
- Para testar no computador, sirva a pasta (por exemplo `python3 -m http.server`): abrindo o `index.html` direto do disco, o navegador bloqueia o carregamento dos modelos.
- Realidade aumentada: o botão "Ver em tamanho real" abre uma janela com o `<model-viewer>`, e o botão "Ver no meu espaço" (nativo do componente) escolhe o modo de cada celular: WebXR ou Scene Viewer no Android, Quick Look no iPhone. O `vercel.json` entrega os modelos com o tipo de arquivo certo.
- Diagnóstico de AR: abra `/ar-teste.html` no celular. Ela testa a AR com um modelo de exemplo do Google e com um modelo nosso, e mostra as informações do aparelho.
