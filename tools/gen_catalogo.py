"""Demais produtos do catálogo, a partir das fotos e desenhos técnicos do site.
Medidas cotadas vêm do site; o que não tem cota foi estimado pela foto (indicado em cada função)."""
import sys, math, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from trimesh.visual.material import PBRMaterial
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gen_outros import multicocho as _mc200, u_curve, extrude_yz, hidramax

def mat(name, rgb, metal=0.0, rough=0.6):
    return PBRMaterial(name=name, baseColorFactor=[*rgb, 1.0], metallicFactor=metal, roughnessFactor=rough, doubleSided=True)

def paint(m, material):
    m.visual = trimesh.visual.TextureVisuals(material=material)
    return m

def scene_of(*named):
    s = trimesh.Scene()
    for name, mesh in named:
        s.add_geometry(mesh, node_name=name, geom_name=name)
    return s

def bx(x0, y0, z0, x1, y1, z1):
    return trimesh.creation.box(bounds=[[x0, y0, z0], [x1, y1, z1]])

def extrude_xy_along_z(poly, depth, z0=0.0):
    m = trimesh.creation.extrude_polygon(poly, depth)
    m.apply_translation([0, 0, z0])
    return m

def extrude_zy_along_x(poly, length, x0=0.0):
    m = extrude_yz(poly, length)
    m.apply_translation([x0, 0, 0])
    return m

def cyl(p0, p1, r, sec=10):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    c = trimesh.creation.cylinder(radius=r, height=np.linalg.norm(v), sections=sec)
    c.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], v / np.linalg.norm(v)))
    c.apply_translation((p0 + p1) / 2)
    return c

GRAY = mat("polipropileno_cinza", [0.55, 0.58, 0.61], rough=0.55)
GRAY_L = mat("polipropileno_claro", [0.64, 0.66, 0.68], rough=0.55)
DARK = mat("ferragem", [0.16, 0.17, 0.19], metal=0.4, rough=0.45)
BLUEGRAY = mat("polipropileno_azulado", [0.55, 0.61, 0.68], rough=0.55)
ROOF_BLUE = mat("telha_azulada", [0.48, 0.58, 0.70], rough=0.45)
BLACK = mat("polietileno_preto", [0.075, 0.08, 0.088], rough=0.42)

# ---------- cocho em U genérico (perfil Multicocho) ----------
def u_trough(length, hw_in, top, bottom_in, wall=0.022, flange=True, rings=(), x0=None):
    straight = (top - bottom_in) - hw_in
    inner = u_curve(hw_in, top, straight)
    outer = u_curve(hw_in + wall, top, straight)
    x0 = -length / 2 if x0 is None else x0
    parts = [extrude_zy_along_x(Polygon(outer).difference(Polygon(inner)).buffer(0), length, x0)]
    for xc in (x0, x0 + length - 0.02):
        parts.append(extrude_zy_along_x(Polygon(outer).buffer(0), 0.02, xc))
    if flange:
        W = hw_in + wall + 0.012
        fr = Polygon([(x0, -W), (x0 + length, -W), (x0 + length, W), (x0, W)],
                     [[(x0 + 0.03, -hw_in), (x0 + length - 0.03, -hw_in), (x0 + length - 0.03, hw_in), (x0 + 0.03, hw_in)]])
        f = trimesh.creation.extrude_polygon(fr, 0.022)
        f.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
        f.apply_translation([0, top - 0.022, 0])
        parts.append(f)
    ring = Polygon(u_curve(hw_in + wall + 0.012, top - 0.03, straight - 0.03)).difference(Polygon(outer)).buffer(0)
    for xr in rings:
        parts.append(extrude_zy_along_x(ring, 0.045, xr - 0.0225))
    return trimesh.util.concatenate(parts)

# ---------- Multicocho 200 Pé H (rim ~62 cm estimado pela foto) ----------
def multicocho_pe_h():
    TOP = 0.62
    body = u_trough(2.0, 0.29, TOP, TOP - 0.34, rings=(-0.34, 0.34))
    legs = []
    for xe in (-0.93, 0.93):
        for zp in (-0.31, 0.31):
            legs.append(bx(xe - 0.03, 0, zp - 0.03, xe + 0.03, TOP, zp + 0.03))    # montantes
        legs.append(bx(xe - 0.03, TOP - 0.06, -0.34, xe + 0.03, TOP, 0.34))        # travessa de cima
        legs.append(bx(xe - 0.03, 0.20, -0.34, xe + 0.03, 0.26, 0.34))             # travessa de baixo
        for sgn in (-1, 1):                                                        # mãos-francesas
            legs.append(cyl((xe, 0.26, sgn * 0.31), (xe, 0.42, sgn * 0.12), 0.018))
        # placa da cabeceira acompanhando o U
        cap = Polygon(u_curve(0.315, TOP, (0.34 - 0.29))).buffer(0)
        legs.append(extrude_zy_along_x(cap, 0.03, xe - 0.015))
    return scene_of(("MH_cocho", paint(body, GRAY)), ("MH_pe", paint(trimesh.util.concatenate(legs), GRAY_L)))

# ---------- Multicocho 250: 2,50 m, 40 cm, altura 25 cm, prof. 23 cm ----------
def multicocho_250():
    TOP, W = 0.25, 0.40
    body = u_trough(2.38, 0.18, TOP, TOP - 0.23, flange=False)
    ends = []
    for xe in (-1.25, 1.19):
        p = Polygon([(-W / 2, 0), (W / 2, 0), (W / 2, TOP), (0.09, TOP), (0.05, TOP - 0.03), (-0.05, TOP - 0.03), (-0.09, TOP), (-W / 2, TOP)])
        ends.append(extrude_zy_along_x(p, 0.06, xe))
    return scene_of(("M250_cocho", paint(trimesh.util.concatenate([body] + ends), GRAY)))

# ---------- Multicocho Confinamento J e Reto/U ----------
def confinamento(kind, n):
    """J: lateral em trapézio (75 cm atrás, 55 cm na frente), cocho encostado na frente e
    aba traseira inclinada subindo até o topo da lateral. U/Reto: lateral retangular de 75 cm."""
    L, hw, wall = 2.0, 0.29, 0.022
    total = n * L
    x0 = -total / 2
    parts_t, parts_p, parts_d = [], [], []
    if kind == "J":
        from shapely.affinity import rotate as srot, translate as strans
        rim, back_h = 0.55, 0.75
        zf, zb = 0.40, -0.45                      # frente e fundo da lateral
        top = lambda z: rim + (back_h - rim) * (zf - z) / (zf - zb)
        theta = math.degrees(math.atan2(back_h - rim, zf - zb))
        # perfil J: o U inteiro inclinado na mesma angulação da lateral (borda da frente a 55 cm,
        # abertura subindo para o fundo) e uma rampa que continua até o topo traseiro (75 cm)
        inner = Polygon(u_curve(hw, 0.0, 0.05))       # 34 cm de profundidade
        outer = Polygon(u_curve(hw + wall, 0.0, 0.05))
        shell = outer.difference(inner).buffer(0)
        zfr = zf - 0.03 - wall                    # borda da frente do cocho, quase no limite da lateral
        shell = strans(shell, zfr - hw, rim)      # coloca a borda da frente em (zfr, rim)
        shell = srot(shell, -theta, origin=(zfr + wall / 2, rim), use_radians=False)
        bz = zfr - 2 * hw - wall / 2              # meio da parede de trás do U, antes de girar
        c, sn = math.cos(math.radians(theta)), math.sin(math.radians(theta))
        dz = bz - (zfr + wall / 2)
        back_rim = (zfr + wall / 2 + dz * c, rim - dz * sn)
        zt = zb + 0.02
        ramp = LineString([back_rim, (zt, top(zt) - 0.012)]).buffer(0.012, cap_style=2)
        lip = LineString([(zt, top(zt) - 0.012), (zt, top(zt) - 0.09)]).buffer(0.012, cap_style=2)
        profile = unary_union([shell, ramp, lip]).buffer(0.001).buffer(-0.001)
        if profile.geom_type != "Polygon":
            raise ValueError(f"perfil J desconexo: {[round(g.area, 5) for g in profile.geoms]}")
        cap_poly = unary_union([srot(strans(outer, zfr - hw, rim), -theta, origin=(zfr + wall / 2, rim)),
                                Polygon([back_rim, (zt, top(zt)), (zt, top(zt) - 0.09), (back_rim[0], back_rim[1] - 0.09)])]).buffer(0)
        for i in range(n):
            xa = x0 + i * L + 0.03
            parts_t.append(extrude_zy_along_x(profile, L - 0.06, xa))
            for xc in (xa, xa + L - 0.06 - 0.02):     # tampas das pontas do cocho
                parts_t.append(extrude_zy_along_x(cap_poly, 0.02, xc))
        plate = Polygon([(zf, 0), (zb, 0), (zb, back_h), (zf, rim)])
        for i in range(n + 1):
            xe = x0 + i * L - 0.025
            parts_p.append(extrude_zy_along_x(plate, 0.05, xe))
            for zz in (zb + 0.06, zf - 0.07):        # parafusos inox
                for yb in (0.20, top(zz) - 0.12):
                    parts_d.append(cyl((xe - 0.005, yb, zz), (xe + 0.055, yb, zz), 0.012, 8))
            if 0 < i < n:                            # cinta de união, acompanhando a inclinação
                strap = LineString([(zf - 0.02, rim + 0.012), (zt, top(zt) + 0.012)]).buffer(0.012, cap_style=2)
                parts_d.append(extrude_zy_along_x(strap, 0.07, xe - 0.01))
    else:
        rim, back_h, W2 = 0.72, 0.75, 0.36
        for i in range(n):
            parts_t.append(u_trough(L - 0.06, hw, rim, rim - 0.34, flange=False, x0=x0 + i * L + 0.03))
        plate = Polygon([(-W2, 0), (W2, 0), (W2, back_h), (-W2, back_h)])
        for i in range(n + 1):
            xe = x0 + i * L - 0.025
            parts_p.append(extrude_zy_along_x(plate, 0.05, xe))
            for zz in (-W2 + 0.06, W2 - 0.08):
                for yb in (0.20, back_h - 0.12):
                    parts_d.append(cyl((xe - 0.005, yb, zz), (xe + 0.055, yb, zz), 0.012, 8))
            if 0 < i < n:
                parts_d.append(bx(xe - 0.01, rim - 0.01, -hw - 0.03, xe + 0.06, rim + 0.012, hw + 0.03))
    return scene_of((f"CF{kind}_cocho", paint(trimesh.util.concatenate(parts_t), GRAY)),
                    (f"CF{kind}_cabeceira", paint(trimesh.util.concatenate(parts_p), GRAY_L)),
                    (f"CF{kind}_fixacao", paint(trimesh.util.concatenate(parts_d), DARK)))

# ---------- Autoalimentadores (Creep Feeding e Autoabastecimento) ----------
def autoalimentador(inner_len, total_h, trough_y, roof_len, roof_w, panel_w):
    hopper_h = 0.56
    pt = 0.10                                     # espessura das laterais
    half = inner_len / 2
    roof_y = total_h - 0.04
    parts_p, parts_h, parts_r, parts_d = [], [], [], []
    for sx in (-1, 1):
        x_in = sx * half
        x_out = sx * (half + pt)
        a, b = sorted((x_in, x_out))
        parts_p.append(bx(a, 0, -panel_w / 2, b, roof_y - 0.06, panel_w / 2))
        # frisos verticais e furos de regulagem na face externa
        xf = b if sx > 0 else a
        for zf in (-panel_w / 2 + 0.08, panel_w / 2 - 0.08):
            parts_d.append(bx(xf - 0.008, 0.05, zf - 0.012, xf + 0.008, roof_y - 0.12, zf + 0.012))
            for yy in (0.35, 0.55, 0.75) if total_h < 1.4 else (0.55, 0.85, 1.15):
                parts_d.append(bx(xf - 0.012, yy, zf - 0.05, xf + 0.012, yy + 0.025, zf + 0.05))
    # cochos dos dois lados (bandeja com borda)
    tw = panel_w / 2
    tray = Polygon([(-tw, trough_y), (tw, trough_y), (tw, trough_y + 0.10), (tw - 0.03, trough_y + 0.10), (tw - 0.05, trough_y + 0.03),
                    (-tw + 0.05, trough_y + 0.03), (-tw + 0.03, trough_y + 0.10), (-tw, trough_y + 0.10)])
    parts_h.append(extrude_zy_along_x(tray, inner_len, -half))
    # reservatório em V (mais largo em cima)
    top_y, bot_y = trough_y + 0.10 + hopper_h, trough_y + 0.10
    hop = Polygon([(-0.32, top_y), (0.32, top_y), (0.30, top_y - 0.02), (0.06, bot_y + 0.06), (0.06, bot_y + 0.02),
                   (-0.06, bot_y + 0.02), (-0.06, bot_y + 0.06), (-0.30, top_y - 0.02)])
    hop_in = Polygon([(-0.29, top_y + 0.05), (0.29, top_y + 0.05), (0.04, bot_y + 0.07), (-0.04, bot_y + 0.07)])
    parts_h.append(extrude_zy_along_x(hop.difference(hop_in).buffer(0), inner_len, -half))
    for xc in (-half, half - 0.02):
        parts_h.append(extrude_zy_along_x(hop, 0.02, xc))
    # régua horizontal no meio do reservatório (vista frontal)
    parts_d.append(bx(-half, (top_y + bot_y) / 2 - 0.01, 0.20, half, (top_y + bot_y) / 2 + 0.01, 0.23))
    parts_d.append(bx(-half, (top_y + bot_y) / 2 - 0.01, -0.23, half, (top_y + bot_y) / 2 + 0.01, -0.20))
    # vigas e telhado ondulado
    for zb in (-panel_w / 2 + 0.05, panel_w / 2 - 0.05):
        parts_d.append(bx(-half - pt, roof_y - 0.07, zb - 0.025, half + pt, roof_y - 0.01, zb + 0.025))
    parts_d.append(bx(-0.03, roof_y - 0.07, -panel_w / 2, 0.03, roof_y - 0.01, panel_w / 2))
    nu, nv = int(roof_len / 0.018), 4
    us = np.linspace(-roof_len / 2, roof_len / 2, nu)
    zs = np.linspace(-roof_w / 2, roof_w / 2, nv)
    lam = 0.13
    V = [(u, roof_y + 0.022 * math.sin(2 * math.pi * u / lam) - 0.03 * (z / roof_w), z) for z in zs for u in us]
    F = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j * nu + i
            F += [(a, a + 1, a + nu + 1), (a, a + nu + 1, a + nu)]
    roof = trimesh.Trimesh(np.array(V), np.array(F), process=False)
    return scene_of(("AF_laterais", paint(trimesh.util.concatenate(parts_p), BLUEGRAY)),
                    ("AF_reservatorio", paint(trimesh.util.concatenate(parts_h), BLUEGRAY)),
                    ("AF_ferragem", paint(trimesh.util.concatenate(parts_d), DARK)),
                    ("AF_telhado", paint(roof, ROOF_BLUE)))

# ---------- Nutrisilo: 1,20 x 1,30 m, corpo 80 cm, fechado 1,05 m, tampa abre 105° ----------
def frustum(x0, z0, x1, z1, y0, y1, xb0, zb0, xb1, zb1, open_top=False):
    """caixa com topo (x0..x1, z0..z1) em y1 e base (xb0..xb1, zb0..zb1) em y0"""
    V = np.array([[xb0, y0, zb0], [xb1, y0, zb0], [xb1, y0, zb1], [xb0, y0, zb1],
                  [x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], float)
    F = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
    if open_top:
        F = [f for f in F if f not in ([4, 5, 6], [4, 6, 7])]
    return trimesh.Trimesh(V, np.array(F), process=False)

def nutrisilo(open_deg=105):
    W, D, H = 1.20, 1.30, 0.80
    body = [frustum(-W / 2 + 0.03, -D / 2 + 0.03, W / 2 - 0.03, D / 2 - 0.03, 0.0, H - 0.04, -W / 2 + 0.10, -D / 2 + 0.10, W / 2 - 0.10, D / 2 - 0.10, open_top=True)]
    body.append(bx(-W / 2, H - 0.05, -D / 2, -0.545, H, D / 2))
    body += [bx(0.545, H - 0.05, -D / 2, W / 2, H, D / 2), bx(-W / 2, H - 0.05, -D / 2, W / 2, H, -0.56), bx(-W / 2, H - 0.05, 0.56, W / 2, H, D / 2)]
    for sx in (-1, 1):   # alças verticais nas laterais e na frente
        body.append(bx(sx * (W / 2 - 0.10) - 0.012, 0.08, -0.09, sx * (W / 2 - 0.10) + 0.012 + sx * 0.03, H - 0.12, 0.09))
    body.append(bx(-0.09, 0.08, D / 2 - 0.11, 0.09, H - 0.12, D / 2 - 0.07))
    body.append(bx(-0.09, 0.08, -D / 2 + 0.07, 0.09, H - 0.12, -D / 2 + 0.11))
    # tampa modelada com a dobradiça na origem (fundo do silo); o nó gira em X
    lid = [frustum(-W / 2 + 0.04, 0.04, W / 2 - 0.04, D - 0.01, 0.02, 0.22, -W / 2 - 0.02, 0.0, W / 2 + 0.02, D + 0.03),
           bx(-W / 2 - 0.02, -0.03, -0.005, W / 2 + 0.02, 0.03, 0.03)]
    lid += [bx(-W / 2 - 0.02, -0.03, D, W / 2 + 0.02, 0.03, D + 0.035), bx(-W / 2 - 0.02, -0.03, 0, -W / 2 + 0.01, 0.03, D + 0.03),
            bx(W / 2 - 0.01, -0.03, 0, W / 2 + 0.02, 0.03, D + 0.03)]
    for xr in (-0.26, 0.26):      # nervuras da tampa
        lid.append(bx(xr - 0.07, 0.215, 0.25, xr + 0.07, 0.25, D - 0.25))
    for xr in (-0.35, 0.35):      # dobradiças
        lid.append(cyl((xr - 0.06, 0.0, 0.0), (xr + 0.06, 0.0, 0.0), 0.03, 12))
    lid_m = paint(trimesh.util.concatenate(lid), BLACK)
    s = scene_of(("NS_corpo", paint(trimesh.util.concatenate(body), BLACK)))
    T = trimesh.transformations.translation_matrix([0, H, -D / 2 - 0.02])
    R = trimesh.transformations.rotation_matrix(-math.radians(open_deg), [1, 0, 0])
    s.add_geometry(lid_m, node_name="NS_tampa", geom_name="NS_tampa", transform=T @ R)
    return s

# ---------- Cocho Matriz (10, 20 e 42 L) ----------
def matriz(W, L, hf, hb):
    t = 0.018
    outline = [(0.0, hf), (0.025, hf * 0.55), (0.08 * L, 0.05), (0.22 * L, 0.0), (0.55 * L, 0.0), (0.80 * L, 0.04),
               (0.95 * L, 0.18 * hb), (1.0 * L, 0.55 * hb), (0.97 * L, 0.85 * hb), (0.90 * L, hb)]
    shell = LineString(outline).buffer(t / 2, cap_style=2, join_style=1)
    top = [(0.90 * L, hb), (0.55 * L, hf + 0.35 * (hb - hf)), (0.0, hf)]
    side = Polygon(outline + top[1:-1]).buffer(0)
    parts = [extrude_zy_along_x(shell, W - 2 * t, -W / 2 + t)]
    for xs in (-W / 2, W / 2 - t):
        parts.append(extrude_zy_along_x(side, t, xs))
    m = trimesh.util.concatenate(parts)
    m.apply_translation([0, 0, -L / 2])
    return scene_of(("MZ_cocho", paint(m, mat("polipropileno_matriz", [0.72, 0.73, 0.74], rough=0.55))))

# ---------- Cocho Leitão (estimado pela foto, ~5 L) ----------
def leitao():
    out = frustum(-0.20, -0.10, 0.20, 0.10, 0.0, 0.10, -0.245, -0.13, 0.245, 0.13)
    inner = frustum(-0.185, -0.085, 0.185, 0.085, 0.025, 0.105, -0.175, -0.075, 0.175, 0.075)
    # parede: sólido externo menos cavidade (feito em faces para não depender de booleanos)
    V_o, V_i = out.vertices, inner.vertices
    faces = [[0, 2, 1], [0, 3, 2], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
    V = np.vstack([V_o, V_i])
    F = list(faces)
    F += [[a + 8, c + 8, b + 8] for a, b, c in faces]          # cavidade (normais para dentro)
    for a, b in ((4, 5), (5, 6), (6, 7), (7, 4)):               # borda superior
        F += [[a, b, b + 8], [a, b + 8, a + 8]]
    mesh = trimesh.Trimesh(V, np.array(F), process=False)
    return scene_of(("LT_cocho", paint(mesh, mat("polipropileno_grafite", [0.30, 0.31, 0.33], rough=0.6))))

# ---------- Bandeja (estimada pela foto, ~1,0 x 1,0 m) ----------
def bandeja():
    S, h, r = 1.0, 0.06, 0.035
    parts = [bx(-S / 2, 0, -S / 2, S / 2, 0.012, S / 2)]
    parts += [bx(-S / 2, 0, -S / 2, S / 2, h, -S / 2 + r), bx(-S / 2, 0, S / 2 - r, S / 2, h, S / 2),
              bx(-S / 2, 0, -S / 2, -S / 2 + r, h, S / 2), bx(S / 2 - r, 0, -S / 2, S / 2, h, S / 2)]
    return scene_of(("BJ_bandeja", paint(trimesh.util.concatenate(parts), mat("polipropileno_bandeja", [0.58, 0.60, 0.62], rough=0.55))))

# ---------- Piso Vazado (estimado pela foto, ~1,20 x 0,40 m) ----------
def piso():
    Lp, Wp, th = 1.20, 0.40, 0.035
    plate = sbox(-Lp / 2, -Wp / 2, Lp / 2, Wp / 2)
    holes = []
    for i in range(8):
        for j in range(3):
            cx, cz = -Lp / 2 + 0.09 + i * 0.146, -0.12 + j * 0.12
            holes.append(sbox(cx - 0.045, cz - 0.014, cx + 0.045, cz + 0.014))
    p = plate.difference(unary_union(holes))
    top = trimesh.creation.extrude_polygon(p, th)
    top.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    top.apply_translation([0, 0.08 - th, 0])
    parts = [top]
    for zr in (-Wp / 2 + 0.01, -0.06, 0.06, Wp / 2 - 0.03):      # vigas por baixo
        parts.append(bx(-Lp / 2 + 0.02, 0.0, zr, Lp / 2 - 0.02, 0.08 - th, zr + 0.02))
    for xr in (-Lp / 2, Lp / 2 - 0.03):
        parts.append(bx(xr, 0.0, -Wp / 2, xr + 0.03, 0.08, Wp / 2))
    return scene_of(("PV_piso", paint(trimesh.util.concatenate(parts), mat("polipropileno_piso", [0.46, 0.48, 0.51], rough=0.6))))

# ---------- Portão (estimado pela foto, ~0,90 x 0,95 m) ----------
def portao():
    Wg, Hg, t = 0.90, 0.95, 0.035
    panel = bx(-Wg / 2, 0.05, -t / 2, Wg / 2, 0.05 + Hg, t / 2)
    hw = []
    for sx in (-1, 1):
        for yh in (0.16, 0.05 + Hg - 0.12):
            x0 = sx * Wg / 2
            a, b = sorted((x0 - sx * 0.12, x0 + sx * 0.03))
            hw.append(bx(a, yh, -t / 2 - 0.012, b, yh + 0.035, t / 2 + 0.012))
    return scene_of(("PT_portao", paint(panel, mat("polipropileno_portao", [0.50, 0.51, 0.50], rough=0.7))),
                    ("PT_ferragem", paint(trimesh.util.concatenate(hw), mat("ferragem_portao", [0.22, 0.27, 0.32], metal=0.4, rough=0.45))))

if __name__ == "__main__":
    out = sys.argv[1]
    jobs = {
        "multicocho-200-pe-h": multicocho_pe_h,
        "multicocho-250": multicocho_250,
        "creep-feeding": lambda: autoalimentador(1.48, 1.26, 0.52, 2.15, 1.45, 0.87),
        "autoabastecimento": lambda: autoalimentador(2.00, 1.70, 0.90, 2.46, 1.62, 1.16),
        "hidramax-1300": lambda: hidramax("Hidramax 1300", (2.15 / 1.70, 0.69 / 0.50, 1.22 / 1.00)),
        "nutrisilo": nutrisilo,
        "matriz-10": lambda: matriz(0.33, 0.48, 0.25, 0.45),
        "matriz-20": lambda: matriz(0.51, 0.43, 0.27, 0.55),
        "matriz-42": lambda: matriz(0.51, 0.50, 0.33, 0.55),
        "cocho-leitao": leitao,
        "bandeja": bandeja,
        "piso-vazado": piso,
        "portao": portao,
    }
    for n in (1, 2, 3):
        jobs[f"confinamento-j-{n}"] = (lambda n=n: confinamento("J", n))
        jobs[f"confinamento-u-{n}"] = (lambda n=n: confinamento("U", n))
    only = sys.argv[2:] or list(jobs)
    for name in only:
        jobs[name]().export(f"{out}/{name}.glb")
        print("ok", name)
