"""Multicocho 200 e Hidramax 600 em 3D, a partir dos desenhos técnicos e fotos do site.
Multicocho 200: 1,98 m x 65 cm, altura 40 cm, profundidade 34 cm, fundo em U, 2 anéis, 4 pés.
Hidramax 600: oval 1,70 x 1,00 m, altura 50 cm, laterais em degraus, caixa de boia, 2 travessas, sapatas."""
import sys, math, numpy as np, trimesh
from shapely.geometry import Polygon
from trimesh.visual.material import PBRMaterial
from PIL import Image, ImageDraw, ImageFont

def mat(name, rgb, metal=0.0, rough=0.6, **kw):
    return PBRMaterial(name=name, baseColorFactor=[*rgb, 1.0], metallicFactor=metal, roughnessFactor=rough, doubleSided=True, **kw)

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

# ================= MULTICOCHO 200 =================
MC_GRAY = mat("polipropileno_cinza", [0.55, 0.58, 0.61], rough=0.55)

def u_curve(hw, top, straight, k=30):
    """U de fundo semicircular: reto até `straight` abaixo do topo e depois meia-volta."""
    pts = [(hw, top)]
    cy = top - straight
    for t in np.linspace(0, math.pi, k):
        pts.append((hw * math.cos(t), cy - hw * math.sin(t)))
    pts.append((-hw, top))
    return pts

def multicocho():
    TOP, LEN, W = 0.40, 1.98, 0.65
    hw_in, wall = 0.29, 0.022
    straight = (TOP - 0.06) - hw_in            # fundo interno a 6 cm do chão
    inner = u_curve(hw_in, TOP, straight)
    outer = u_curve(hw_in + wall, TOP, straight)
    poly = Polygon(outer).difference(Polygon(inner)).buffer(0)
    body_len = LEN - 0.05
    body = extrude_yz(poly, body_len)
    body.apply_translation([-body_len / 2, 0, 0])
    parts = [body]
    # pontas inclinadas: tampas com o perfil externo, inclinadas para dentro
    cap_poly = Polygon(outer).buffer(0)
    tilt = math.radians(9)
    for side in (-1, 1):
        cap = extrude_yz(cap_poly, 0.02)
        cap.apply_translation([-0.01, 0, 0])
        R = trimesh.transformations.rotation_matrix(-side * tilt, [0, 0, 1], [0, TOP, 0])
        cap.apply_transform(R)
        cap.apply_translation([side * (LEN / 2 - 0.04), 0, 0])
        parts.append(cap)
    # aba (moldura) no topo
    fr = Polygon([(-LEN / 2, -W / 2), (LEN / 2, -W / 2), (LEN / 2, W / 2), (-LEN / 2, W / 2)],
                 [[(-LEN / 2 + 0.04, -hw_in), (LEN / 2 - 0.04, -hw_in), (LEN / 2 - 0.04, hw_in), (-LEN / 2 + 0.04, hw_in)]])
    flange = trimesh.creation.extrude_polygon(fr, 0.025)
    flange.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    flange.apply_translation([0, TOP - 0.025, 0])
    parts.append(flange)
    # anéis de reforço
    ring = Polygon(u_curve(hw_in + wall + 0.012, TOP - 0.03, straight - 0.03)).difference(Polygon(outer)).buffer(0)
    for xr in (-0.34, 0.34):
        r = extrude_yz(ring, 0.045)
        r.apply_translation([xr - 0.0225, 0, 0])
        parts.append(r)
    # pés
    for xf in (-0.80, 0.80):
        for zf in (-0.12, 0.12):
            f = trimesh.creation.box(extents=[0.07, 0.07, 0.07])
            f.apply_translation([xf, 0.035, zf])
            parts.append(f)
    m = paint(trimesh.util.concatenate(parts), MC_GRAY)
    s = trimesh.Scene()
    s.add_geometry(m, node_name="MC_cocho", geom_name="MC_cocho")
    return s

# ================= HIDRAMAX 600 =================
HX_BLACK = mat("polietileno_preto", [0.07, 0.075, 0.085], rough=0.42)
HX_BLUE = mat("boia_azul", [0.10, 0.38, 0.85], rough=0.35)
LEN_H, WID_H, H_H = 1.70, 1.00, 0.50

def stadium(inset, y, nseg=16):
    a, b = LEN_H / 2 - inset, WID_H / 2 - inset
    r, s = b, a - b
    pts = []
    for t in np.linspace(-math.pi / 2, math.pi / 2, nseg, endpoint=False):   # ponta direita
        pts.append((s + r * math.cos(t), y, r * math.sin(t)))
    for u in np.linspace(s, -s, nseg, endpoint=False):                      # lado de cima
        pts.append((u, y, r))
    for t in np.linspace(math.pi / 2, 3 * math.pi / 2, nseg, endpoint=False):  # ponta esquerda
        pts.append((-s + r * math.cos(t), y, r * math.sin(t)))
    for u in np.linspace(-s, s, nseg, endpoint=False):                      # lado de baixo
        pts.append((u, y, -r))
    return np.array(pts)

def loft(rings, cap_end=False):
    V, F = [], []
    n = len(rings[0])
    for ring in rings:
        V.extend(ring)
    for j in range(len(rings) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            c, d = a + n, b + n
            F += [(a, b, d), (a, d, c)]
    if cap_end:
        last = rings[-1]
        ci = len(V)
        V.append(last.mean(axis=0))
        base = (len(rings) - 1) * n
        for i in range(n):
            F.append((base + i, ci, base + (i + 1) % n))
    return trimesh.Trimesh(np.array(V), np.array(F), process=False)

def logo_texture(label="Hidramax 600"):
    W, H = 1400, 180
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    obl = "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"
    try:
        f1, f2, f3 = ImageFont.truetype(bold, 92), ImageFont.truetype(bold, 30), ImageFont.truetype(obl, 58)
    except OSError:
        f1 = f2 = f3 = ImageFont.load_default()
    # símbolo: hexágono com triângulo, em traço branco
    cx, cy, r = 80, 90, 62
    hexp = [(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)]
    d.polygon(hexp, outline=(255, 255, 255, 255), width=9)
    d.polygon([(cx, cy - 34), (cx + 34, cy + 26), (cx - 34, cy + 26)], outline=(255, 255, 255, 255), width=8)
    d.text((170, 22), "ALTERNATIVA", font=f1, fill=(255, 255, 255, 255))
    d.text((560, 125), "PLÁSTICOS", font=f2, fill=(255, 255, 255, 255))
    tw = d.textbbox((0, 0), label, font=f3)[2]
    d.text((W - tw - 20, 52), label, font=f3, fill=(255, 255, 255, 255))
    return img

def hidramax(label="Hidramax 600", scale=(1.0, 1.0, 1.0)):
    s = trimesh.Scene()
    parts = []
    # corpo externo em degraus (inset, y)
    prof = [(0.00, 0.50), (0.00, 0.44), (0.05, 0.44), (0.07, 0.33), (0.10, 0.33), (0.12, 0.22),
            (0.15, 0.22), (0.17, 0.10), (0.20, 0.10), (0.21, 0.0)]
    outer = loft([stadium(i, y) for i, y in prof], cap_end=True)
    # borda superior (anel plano)
    top = loft([stadium(0.0, 0.50), stadium(0.07, 0.50)])
    # parede interna e fundo
    inner = loft([stadium(0.07, 0.50), stadium(0.085, 0.46), stadium(0.10, 0.46), stadium(0.20, 0.09)], cap_end=True)
    parts += [outer, top, inner]
    # sapatas (blocos de apoio)
    for x0, x1 in ((-0.33, 0.33), (0.52, 0.74)):
        b = trimesh.creation.box(bounds=[[x0, 0.0, -0.385], [x1, 0.30, 0.385]])
        parts.append(b)
        for yb in (0.10, 0.20):   # frisos das sapatas
            fr = trimesh.creation.box(bounds=[[x0, yb - 0.006, -0.392], [x1, yb + 0.006, 0.392]])
            parts.append(fr)
    # travessas no topo
    for xt in (-0.29, 0.28):
        parts.append(trimesh.creation.box(bounds=[[xt - 0.03, 0.455, -0.43], [xt + 0.03, 0.49, 0.43]]))
    # caixa da boia (capô arredondado na ponta)
    prof_box = Polygon([(0.0, 0.0), (0.27, 0.0), (0.27, 0.22)] +
                       [(0.20 + 0.07 * math.cos(t), 0.22 + 0.07 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 8)] +
                       [(0.07 + 0.07 * math.cos(t), 0.22 + 0.07 * math.sin(t)) for t in np.linspace(math.pi / 2, math.pi, 8)] +
                       [(0.0, 0.22)])
    box = trimesh.creation.extrude_polygon(prof_box, 0.50)       # XY, extrusão em Z
    box.apply_translation([0.75, 0.31, -0.25])
    parts.append(box)
    body = paint(trimesh.util.concatenate(parts), HX_BLACK)
    s.add_geometry(body, node_name="HX_corpo", geom_name="HX_corpo")
    # boia azul e haste
    ball = trimesh.creation.icosphere(subdivisions=2, radius=0.045)
    ball.apply_translation([0.66, 0.43, -0.06])
    arm = trimesh.creation.cylinder(radius=0.008, height=0.12, sections=8)
    arm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    arm.apply_translation([0.73, 0.44, -0.06])
    s.add_geometry(paint(trimesh.util.concatenate([ball, arm]), HX_BLUE), node_name="HX_boia", geom_name="HX_boia")
    # marca na lateral (decalque)
    img = logo_texture(label)
    z = WID_H / 2 - 0.055
    x0, x1, y0, y1 = -0.31, 0.33, 0.35, 0.43
    V = np.array([[x0, y0, 0.440], [x1, y0, 0.440], [x1, y1, 0.455], [x0, y1, 0.455]])
    F = np.array([[0, 1, 2], [0, 2, 3]])
    uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    dm = PBRMaterial(name="marca", baseColorTexture=img, baseColorFactor=[255, 255, 255, 255], alphaMode="BLEND", doubleSided=False, roughnessFactor=0.5, metallicFactor=0)
    decal = trimesh.Trimesh(V, F, process=False)
    decal.visual = trimesh.visual.TextureVisuals(uv=uv, material=dm)
    s.add_geometry(decal, node_name="HX_marca", geom_name="HX_marca")
    if scale != (1.0, 1.0, 1.0):
        S = np.diag([*scale, 1.0])
        for g in s.geometry.values():
            g.apply_transform(S)
    return s

if __name__ == "__main__":
    out = sys.argv[1]
    multicocho().export(f"{out}/multicocho-200.glb")
    hidramax().export(f"{out}/hidramax-600.glb")
    print("ok")
