"""Protecocho em 3D (1 a 5 módulos), refeito a partir do desenho técnico e da foto do site.
Medidas cotadas: arco do telhado 2,70 m, altura 1,90 m, borda do cocho a 65 cm, abertura 65 cm,
profundidade 34 cm, módulo 2,00 m (1,98 m entre laterais). Proporções restantes estimadas pela foto.
Unidades em metros, Y para cima, X ao longo do comprimento."""
import sys, math, numpy as np, trimesh
from shapely.geometry import Polygon
from trimesh.visual.material import PBRMaterial

L = 2.0
RIM, OPEN, DEPTH = 0.65, 0.65, 0.34
SPAN, PEAK, EDGE = 2.70, 1.90, 1.50           # arco: vão, topo, altura nas bordas
RISE = PEAK - EDGE
R = ((SPAN / 2) ** 2 + RISE ** 2) / (2 * RISE)  # raio do arco
YC = PEAK - R
TH_MAX = math.asin((SPAN / 2) / R)
TILE_W = 0.85
OVER = 0.25                                     # beiral do telhado além das laterais

def mat(name, rgb, metal=0.0, rough=0.6):
    return PBRMaterial(name=name, baseColorFactor=[*rgb, 1.0], metallicFactor=metal, roughnessFactor=rough, doubleSided=True)

M_PLAST = mat("polipropileno", [0.66, 0.70, 0.73], rough=0.55)
M_COCHO = mat("polipropileno_cocho", [0.62, 0.66, 0.69], rough=0.5)
M_FERRO = mat("ferragem_epoxi", [0.42, 0.45, 0.48], metal=0.5, rough=0.4)
M_TELHA = mat("telha_plastica", [0.74, 0.77, 0.79], rough=0.5)

def paint(m, material):
    m.visual = trimesh.visual.TextureVisuals(material=material)
    return m

T_YZ = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float)
def extrude_yz(poly, length):
    m = trimesh.creation.extrude_polygon(poly, length)
    m.apply_transform(T_YZ)
    if m.volume < 0:
        m.invert()
    return m

def arc_y(z, inset=0.0):
    return YC + math.sqrt(max((R - inset) ** 2 - z * z, 0))

def tube(p0, p1, r=0.02):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    n = np.linalg.norm(v)
    c = trimesh.creation.cylinder(radius=r, height=n, sections=12)
    c.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], v / n))
    c.apply_translation((p0 + p1) / 2)
    return c

def polyline_tube(pts, r):
    return trimesh.util.concatenate([tube(a, b, r) for a, b in zip(pts[:-1], pts[1:])])

# ---------- lateral (painel em "taça") ----------
BOT_HW, KNEE, TOP_HW = 0.40, 0.80, 1.08
def panel_outline(n_curve=14, n_top=24):
    top_y = arc_y(TOP_HW, 0.10)
    right = [(BOT_HW, 0.0), (BOT_HW, KNEE)]
    for i in range(1, n_curve + 1):                 # curva côncava até o canto superior
        t = i / n_curve
        c = (BOT_HW + 0.12, KNEE + 0.48)
        z = (1 - t) ** 2 * BOT_HW + 2 * (1 - t) * t * c[0] + t * t * TOP_HW
        y = (1 - t) ** 2 * KNEE + 2 * (1 - t) * t * c[1] + t * t * top_y
        right.append((z, y))
    top = [(TOP_HW - 2 * TOP_HW * i / n_top, 0) for i in range(1, n_top)]
    top = [(z, arc_y(z, 0.10)) for z, _ in top]
    left = [(-z, y) for z, y in reversed(right)]
    return right + top + left

def lateral(x):
    pts = panel_outline()
    m = extrude_yz(Polygon(pts), 0.05)
    m.apply_translation([x - 0.025, 0, 0])
    return paint(m, M_PLAST)

def lateral_aro(x):
    pts = panel_outline()
    parts = []
    for dx in (-0.03, 0.03):                         # cantoneira dos dois lados do painel
        p3 = [(x + dx, y, z) for z, y in pts]
        parts.append(polyline_tube(p3, 0.016))
        # nervura central e faixas horizontais
        parts.append(tube((x + dx, 0.0, 0), (x + dx, arc_y(0, 0.10), 0), 0.018))
        for yb in (0.62, 1.30):
            hw = BOT_HW if yb <= KNEE else 0.56
            parts.append(tube((x + dx, yb, -hw), (x + dx, yb, hw), 0.016))
    # arco metálico sobre o topo da lateral, apoio das telhas
    th = math.asin(TOP_HW / (R - 0.04))
    arc = [(x, YC + (R - 0.04) * math.cos(t), (R - 0.04) * math.sin(t)) for t in np.linspace(-th, th, 22)]
    parts.append(polyline_tube(arc, 0.022))
    return paint(trimesh.util.concatenate(parts), M_FERRO)

# ---------- cocho (fundo arredondado) ----------
def trough_curve(hw, depth, top, k=28):
    out = []
    for t in np.linspace(0, math.pi, k):
        z = hw * math.cos(t)
        y = top - depth * (math.sin(t) ** 0.75)
        out.append((z, y))
    return out

def cocho(x0, x1):
    inner = trough_curve(OPEN / 2, DEPTH, RIM)
    outer = trough_curve(OPEN / 2 + 0.03, DEPTH + 0.03, RIM)
    lip = [(OPEN / 2 + 0.05, RIM + 0.015), (OPEN / 2 + 0.05, RIM - 0.03)]
    poly = Polygon([(OPEN / 2, RIM + 0.015)] + inner + [(-OPEN / 2, RIM + 0.015), (-OPEN / 2 - 0.05, RIM + 0.015), (-OPEN / 2 - 0.05, RIM - 0.03)]
                   + list(reversed(outer)) + list(reversed(lip)))
    poly = poly.buffer(0)
    length = x1 - x0
    parts = [extrude_yz(poly, length)]
    parts[0].apply_translation([x0, 0, 0])
    # anéis de reforço e tampas das pontas
    ring_poly = Polygon(trough_curve(OPEN / 2 + 0.045, DEPTH + 0.045, RIM - 0.02) + list(reversed(outer))).buffer(0)
    for f in (1 / 3, 2 / 3):
        r = extrude_yz(ring_poly, 0.05)
        r.apply_translation([x0 + f * length - 0.025, 0, 0])
        parts.append(r)
    cap = Polygon(outer).buffer(0)
    for xc in (x0, x1 - 0.02):
        c = extrude_yz(cap, 0.02)
        c.apply_translation([xc, 0, 0])
        parts.append(c)
    return paint(trimesh.util.concatenate(parts), M_COCHO)

# ---------- telha ondulada em arco ----------
def telha(x0, lift):
    nu, nv = 34, 30
    us = np.linspace(0, TILE_W, nu)
    ths = np.linspace(-TH_MAX, TH_MAX, nv)
    amp, lam = 0.013, TILE_W / 11
    V = []
    for th in ths:
        for u in us:
            rr = R + 0.02 + lift + amp * math.sin(2 * math.pi * u / lam)
            V.append((x0 + u, YC + rr * math.cos(th), rr * math.sin(th)))
    F = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j * nu + i
            F += [(a, a + 1, a + nu + 1), (a, a + nu + 1, a + nu)]
    m = trimesh.Trimesh(np.array(V), np.array(F), process=False)
    return paint(m, M_TELHA)

def configure(module_len=2.0, open_=0.65, depth=0.34):
    global L, OPEN, DEPTH
    L, OPEN, DEPTH = module_len, open_, depth

def build(n):
    scene = trimesh.Scene()
    total = n * L
    off = -total / 2
    def add(name, mesh):
        mesh.apply_translation([off, 0, 0])
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    for i in range(n + 1):
        add(f"C2_lateral_{i}", lateral(i * L))
        add(f"C2_lateral_{i}_ferragem", lateral_aro(i * L))
    for i in range(n):
        add(f"C1_cocho_{i}", cocho(i * L + 0.06, (i + 1) * L - 0.06))
    # C4: tubos de 2,30 m ligando as laterais, apoio das telhas
    for i in range(n):
        for k, th in enumerate(np.linspace(-TH_MAX * 0.88, TH_MAX * 0.88, 5)):
            rr = R - 0.035
            y, z = YC + rr * math.cos(th), rr * math.sin(th)
            add(f"C4_tubo_{i}_{k}", paint(tube((i * L - 0.15, y, z), (i * L + L + 0.15, y, z), 0.02), M_FERRO))
    # C5: telhas 2,70 x 0,85 m com sobreposição
    length = total + 2 * OVER
    cnt = math.ceil((length - TILE_W) / 0.78) + 1
    step = (length - TILE_W) / (cnt - 1)
    for j in range(cnt):
        add(f"C5_telha_{j}", telha(-OVER + j * step, 0.004 * (j % 2)))
    return scene

if __name__ == "__main__":
    out = sys.argv[1]
    configure(2.0, 0.65, 0.34)
    for n in range(1, 6):
        build(n).export(f"{out}/protecocho-{n * 200}.glb")
    configure(2.5, 0.40, 0.23)
    for n in range(1, 5):
        build(n).export(f"{out}/protecocho-{n * 250}.glb")
    print("ok")
