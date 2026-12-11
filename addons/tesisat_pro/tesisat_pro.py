# -*- coding: utf-8 -*-
# =============================================================================
#  TESİSAT PRO  -  Blender için Su & Elektrik Tesisatı Eklentisi
#  Yapımcı / Yayıncı : Emrullah ALKAÇ
# =============================================================================
#  Özellikler
#   * Fare ile boru / hat çizimi (çap, et kalınlığı, malzeme, hat tipi)
#   * Çizerken canlı kılavuz ölçü çizgisi + uzunluk etiketi
#   * Klavyeden tam uzunluk girişi (ör. 2 yazıp Enter = 2 m)
#   * X / Y / Z eksen kilidi, açı yakalama, ızgara yakalama
#   * Boru uçlarına / parça ağızlarına otomatik yapışma (port yakalama)
#   * Köşelerde otomatik dirsek
#   * 60'a yakın hazır su ve elektrik tesisatı elemanı
#   * Duvar / tavan / zemin yüzeyine otomatik yerleştirme
#   * Metraj (malzeme listesi) + CSV dışa aktarma
# =============================================================================

bl_info = {
    "name": "Tesisat Pro - Su & Elektrik Tesisatı",
    "author": "Emrullah ALKAÇ",
    "version": (1, 0, 0),
    "blender": (3, 6, 0),
    "location": "3D Görünüm > Kenar Çubuğu (N) > Tesisat",
    "description": "Su ve elektrik tesisatı elemanlarını fare ile çizme / yerleştirme, "
                   "kılavuz ölçü, otomatik dirsek ve metraj",
    "warning": "",
    "doc_url": "",
    "category": "3D View",
}

import bpy
import bmesh
import math
import csv
import gpu
import blf
from gpu_extras.batch import batch_for_shader
from mathutils import Vector, Matrix, Quaternion, Euler, geometry
from bpy_extras import view3d_utils
from bpy_extras.io_utils import ExportHelper
from bpy.props import (StringProperty, FloatProperty, IntProperty,
                       BoolProperty, EnumProperty, PointerProperty)
from bpy.types import Operator, Panel, PropertyGroup

YAPIMCI = "Emrullah ALKAÇ"

XV = Vector((1.0, 0.0, 0.0))
YV = Vector((0.0, 1.0, 0.0))
ZV = Vector((0.0, 0.0, 1.0))


def V(x, y, z):
    return Vector((x, y, z))


# =============================================================================
#  VERİ TABLOLARI
# =============================================================================
SU_HATLARI = [
    ('SOGUK',  "Soğuk Su",      (0.05, 0.32, 0.95, 1.0)),
    ('SICAK',  "Sıcak Su",      (0.92, 0.08, 0.05, 1.0)),
    ('SIRK',   "Sirkülasyon",   (0.95, 0.35, 0.65, 1.0)),
    ('ISIT_G', "Isıtma Gidiş",  (1.00, 0.38, 0.02, 1.0)),
    ('ISIT_D', "Isıtma Dönüş",  (0.55, 0.25, 0.85, 1.0)),
    ('PIS',    "Pis Su",        (0.55, 0.56, 0.60, 1.0)),
    ('YAGMUR', "Yağmur Suyu",   (0.22, 0.24, 0.27, 1.0)),
    ('GAZ',    "Doğalgaz",      (1.00, 0.78, 0.00, 1.0)),
    ('YANGIN', "Yangın Hattı",  (0.65, 0.00, 0.02, 1.0)),
]
HAT_COLOR = {k: c for k, _, c in SU_HATLARI}
HAT_LABEL = {k: l for k, l, _ in SU_HATLARI}

SU_MALZEME = [
    ('PPR', "PPR"), ('PEX', "PEX"), ('BAKIR', "Bakır"), ('GALVANIZ', "Galvaniz"),
    ('CELIK', "Siyah Çelik"), ('PVC', "PVC"), ('PE', "PE / HDPE"),
]
MALZ_LABEL = dict(SU_MALZEME)

METAL = {
    'BAKIR':    ((0.82, 0.42, 0.24, 1.0), 1.0, 0.30, 0.0),
    'GALVANIZ': ((0.72, 0.74, 0.77, 1.0), 1.0, 0.35, 0.0),
}

# (id, etiket, malzeme, dış çap mm, et mm)
SU_OLCULER = [
    ('OZEL',     "Özel ölçü (elle gir)", None, 0, 0),
    ('PPR_20',   "PPR Ø20 (PN20)",  'PPR', 20, 3.4),
    ('PPR_25',   "PPR Ø25 (PN20)",  'PPR', 25, 4.2),
    ('PPR_32',   "PPR Ø32 (PN20)",  'PPR', 32, 5.4),
    ('PPR_40',   "PPR Ø40 (PN20)",  'PPR', 40, 6.7),
    ('PPR_50',   "PPR Ø50 (PN20)",  'PPR', 50, 8.3),
    ('PPR_63',   "PPR Ø63 (PN20)",  'PPR', 63, 10.5),
    ('PEX_16',   "PEX Ø16",         'PEX', 16, 2.0),
    ('PEX_20',   "PEX Ø20",         'PEX', 20, 2.0),
    ('PEX_26',   "PEX Ø26",         'PEX', 26, 3.0),
    ('BAKIR_15', "Bakır Ø15",       'BAKIR', 15, 1.0),
    ('BAKIR_22', "Bakır Ø22",       'BAKIR', 22, 1.0),
    ('BAKIR_28', "Bakır Ø28",       'BAKIR', 28, 1.2),
    ('GALV_12',  "Galvaniz 1/2\"",  'GALVANIZ', 21.3, 2.65),
    ('GALV_34',  "Galvaniz 3/4\"",  'GALVANIZ', 26.9, 2.65),
    ('GALV_1',   "Galvaniz 1\"",    'GALVANIZ', 33.7, 3.25),
    ('GALV_114', "Galvaniz 1 1/4\"", 'GALVANIZ', 42.4, 3.25),
    ('CELIK_34', "Çelik 3/4\" (gaz/ısıtma)", 'CELIK', 26.9, 2.65),
    ('CELIK_1',  "Çelik 1\" (gaz/ısıtma)",   'CELIK', 33.7, 3.25),
    ('PVC_50',   "PVC Ø50 (pis su)",  'PVC', 50, 1.8),
    ('PVC_75',   "PVC Ø75 (pis su)",  'PVC', 75, 1.8),
    ('PVC_100',  "PVC Ø100 (pis su)", 'PVC', 110, 2.2),
    ('PVC_125',  "PVC Ø125 (pis su)", 'PVC', 125, 2.5),
    ('PVC_160',  "PVC Ø160 (kolon)",  'PVC', 160, 3.2),
    ('PE_32',    "PE Ø32",  'PE', 32, 2.0),
    ('PE_63',    "PE Ø63",  'PE', 63, 3.8),
    ('PE_110',   "PE Ø110", 'PE', 110, 6.6),
]

ELEC_HATLAR = [
    ('SPIRAL',     "Spiral (Flexible) Boru", "Sıva altı spiral elektrik borusu"),
    ('PVC_BORU',   "PVC Elektrik Borusu",    "Sert PVC tesisat borusu"),
    ('NYM',        "NYM Kablo (Antigron)",   "Çok damarlı NYM kablo"),
    ('NYA_FAZ',    "NYA - Faz (Kahverengi)", "Tek damar faz iletkeni"),
    ('NYA_FAZ2',   "NYA - Faz (Siyah)",      "Tek damar faz iletkeni"),
    ('NYA_NOTR',   "NYA - Nötr (Mavi)",      "Tek damar nötr iletkeni"),
    ('NYA_TOPRAK', "NYA - Toprak (Sarı-Yeşil)", "Koruma (topraklama) iletkeni"),
    ('CAT6',       "CAT6 Data Kablosu",      "Zayıf akım / ağ kablosu"),
    ('KOAKS',      "Koaksiyel (TV) Kablo",   "Uydu / TV kablosu"),
    ('KANAL',      "Kablo Kanalı (kapaklı)", "Sıva üstü kapaklı kablo kanalı"),
    ('TAVA',       "Kablo Tavası (açık)",    "Delikli / açık kablo tavası"),
]
ELEC_LABEL = {k: l for k, l, _ in ELEC_HATLAR}

EL_BORU = [('16', "Ø16 mm", ""), ('20', "Ø20 mm", ""), ('25', "Ø25 mm", ""),
           ('32', "Ø32 mm", ""), ('40', "Ø40 mm", "")]
EL_NYM = [('3x1.5', "3x1,5 mm²", ""), ('3x2.5', "3x2,5 mm²", ""), ('3x4', "3x4 mm²", ""),
          ('5x2.5', "5x2,5 mm²", ""), ('5x4', "5x4 mm²", ""), ('5x6', "5x6 mm²", ""),
          ('5x10', "5x10 mm²", "")]
NYM_D = {'3x1.5': 9.5, '3x2.5': 10.5, '3x4': 12.5, '5x2.5': 12.5, '5x4': 14.0,
         '5x6': 16.0, '5x10': 19.5}
EL_NYA = [('1.5', "1,5 mm²", ""), ('2.5', "2,5 mm²", ""), ('4', "4 mm²", ""),
          ('6', "6 mm²", ""), ('10', "10 mm²", ""), ('16', "16 mm²", "")]
NYA_D = {'1.5': 3.0, '2.5': 3.6, '4': 4.2, '6': 4.8, '10': 6.2, '16': 7.3}
EL_KANAL = [('16x16', "16x16 mm", ""), ('25x16', "25x16 mm", ""), ('40x25', "40x25 mm", ""),
            ('40x40', "40x40 mm", ""), ('60x40', "60x40 mm", ""), ('100x60', "100x60 mm", "")]
EL_TAVA = [('100x60', "100x60 mm", ""), ('200x60', "200x60 mm", ""),
           ('300x60', "300x60 mm", ""), ('400x100', "400x100 mm", "")]

# Malzeme paleti: isim -> (renk, metalik, pürüzlülük, ışıma)
PALETTE = {
    "TS_Porselen":    ((0.95, 0.95, 0.93, 1), 0.0, 0.08, 0.0),
    "TS_Krom":        ((0.90, 0.90, 0.92, 1), 1.0, 0.08, 0.0),
    "TS_Pirinc":      ((0.85, 0.65, 0.25, 1), 1.0, 0.25, 0.0),
    "TS_Bakir":       ((0.82, 0.42, 0.24, 1), 1.0, 0.30, 0.0),
    "TS_Kirmizi":     ((0.85, 0.05, 0.04, 1), 0.0, 0.40, 0.0),
    "TS_Mavi":        ((0.05, 0.25, 0.90, 1), 0.0, 0.40, 0.0),
    "TS_Siyah":       ((0.02, 0.02, 0.02, 1), 0.0, 0.50, 0.0),
    "TS_Koyu":        ((0.08, 0.09, 0.10, 1), 0.0, 0.50, 0.0),
    "TS_Beyaz":       ((0.92, 0.92, 0.92, 1), 0.0, 0.35, 0.0),
    "TS_Gri":         ((0.45, 0.47, 0.50, 1), 0.2, 0.50, 0.0),
    "TS_AcikGri":     ((0.75, 0.76, 0.78, 1), 0.0, 0.45, 0.0),
    "TS_Turuncu":     ((0.95, 0.45, 0.05, 1), 0.0, 0.50, 0.0),
    "TS_Sari":        ((1.00, 0.80, 0.05, 1), 0.0, 0.50, 0.0),
    "TS_Yesil":       ((0.10, 0.70, 0.20, 1), 0.0, 0.50, 0.0),
    "TS_Cam":         ((0.55, 0.78, 0.95, 1), 0.0, 0.05, 0.0),
    "TS_Isik":        ((1.00, 0.95, 0.80, 1), 0.0, 0.50, 6.0),
    "TS_Isik_Yesil":  ((0.20, 1.00, 0.30, 1), 0.0, 0.50, 4.0),
    "TS_Elek_Beyaz":  ((0.96, 0.96, 0.94, 1), 0.0, 0.30, 0.0),
    "TS_Elek_Gri":    ((0.62, 0.63, 0.66, 1), 0.0, 0.40, 0.0),
    "TS_Kablo_Faz":   ((0.35, 0.17, 0.06, 1), 0.0, 0.40, 0.0),
    "TS_Kablo_Faz2":  ((0.03, 0.03, 0.03, 1), 0.0, 0.40, 0.0),
    "TS_Kablo_Notr":  ((0.05, 0.30, 0.85, 1), 0.0, 0.40, 0.0),
    "TS_Kablo_Toprak": ((0.55, 0.80, 0.10, 1), 0.0, 0.40, 0.0),
    "TS_Kablo_NYM":   ((0.86, 0.86, 0.84, 1), 0.0, 0.45, 0.0),
    "TS_Kablo_CAT6":  ((0.10, 0.45, 0.90, 1), 0.0, 0.45, 0.0),
    "TS_Kablo_Koaks": ((0.95, 0.95, 0.95, 1), 0.0, 0.45, 0.0),
    "TS_Spiral":      ((0.55, 0.56, 0.58, 1), 0.0, 0.60, 0.0),
    "TS_PVC_Elek":    ((0.88, 0.88, 0.86, 1), 0.0, 0.40, 0.0),
    "TS_Kanal":       ((0.97, 0.97, 0.96, 1), 0.0, 0.35, 0.0),
    "TS_Tava":        ((0.70, 0.72, 0.75, 1), 0.9, 0.35, 0.0),
}


def mat_spec(name):
    if name in PALETTE:
        return PALETTE[name]
    if name.startswith("TS_Hat_"):
        return (HAT_COLOR.get(name[7:], (0.5, 0.5, 0.5, 1.0)), 0.0, 0.35, 0.0)
    if name.startswith("TS_Metal_"):
        return METAL.get(name[9:], ((0.7, 0.7, 0.7, 1.0), 1.0, 0.3, 0.0))
    return ((0.6, 0.6, 0.6, 1.0), 0.0, 0.5, 0.0)


def pipe_mat_name(hat, malz):
    return ("TS_Metal_" + malz) if malz in METAL else ("TS_Hat_" + hat)


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    col, met, rough, emit = mat_spec(name)
    m = bpy.data.materials.new(name)
    m.diffuse_color = col
    m.metallic = met
    m.roughness = rough
    try:
        m.use_nodes = True
    except Exception:
        pass
    try:
        b = m.node_tree.nodes.get("Principled BSDF")
    except Exception:
        b = None
    if b is not None:
        def si(keys, val):
            for k in keys:
                if k in b.inputs:
                    try:
                        b.inputs[k].default_value = val
                    except Exception:
                        pass
                    return
        si(("Base Color",), col)
        si(("Metallic",), met)
        si(("Roughness",), rough)
        if emit > 0:
            si(("Emission Color", "Emission"), col)
            si(("Emission Strength",), emit)
    return m


def fmt_mm(x):
    v = x * 1000.0
    return f"{v:.0f}" if abs(v - round(v)) < 0.05 else f"{v:.1f}"


# =============================================================================
#  GEOMETRİ ARAÇLARI
# =============================================================================
def circle_profile(r, n):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def rect_profile(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def u_profile(w, h, t):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (w / 2 - t, h / 2),
            (w / 2 - t, -h / 2 + t), (-w / 2 + t, -h / 2 + t), (-w / 2 + t, h / 2),
            (-w / 2, h / 2)]


def initial_frame(t):
    t = t.normalized()
    ref = ZV if abs(t.dot(ZV)) < 0.999 else YV
    x = t.cross(ref).normalized()
    y = x.cross(t).normalized()
    return x, y


def clean_points(pts):
    out = []
    for p in pts:
        p = Vector(p)
        if not out or (p - out[-1]).length > 1e-7:
            out.append(p)
    return out


def path_frames(pts):
    n = len(pts)
    tans = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
            if t.length < 1e-6:
                t = pts[i + 1] - pts[i]
        tans.append(t.normalized())
    x, y = initial_frame(tans[0])
    frames = [(x, y)]
    for i in range(1, n):
        q = tans[i - 1].rotation_difference(tans[i])
        x = q @ x
        x = (x - tans[i] * x.dot(tans[i]))
        if x.length < 1e-9:
            x, y = initial_frame(tans[i])
        else:
            x.normalize()
            y = x.cross(tans[i]).normalized()
        frames.append((x, y))
    return frames


def sweep(bm, pts, outer, inner, mat_idx, smooth, scales=None, caps=True):
    """Bir profili (dış + isteğe bağlı iç) yol boyunca süpürür."""
    pts = clean_points(pts)
    if len(pts) < 2:
        return
    frames = path_frames(pts)
    m = len(outer)

    def ring(poly, k):
        p = pts[k]
        x, y = frames[k]
        sc = scales[k] if scales else 1.0
        return [bm.verts.new(p + x * (u * sc) + y * (v * sc)) for (u, v) in poly]

    RO = [ring(outer, k) for k in range(len(pts))]
    RI = [ring(inner, k) for k in range(len(pts))] if inner else None
    side, capf = [], []

    def addf(vs, lst):
        try:
            f = bm.faces.new(vs)
            f.material_index = mat_idx
            lst.append(f)
        except ValueError:
            pass

    for k in range(len(pts) - 1):
        for j in range(m):
            j2 = (j + 1) % m
            addf((RO[k][j], RO[k][j2], RO[k + 1][j2], RO[k + 1][j]), side)
            if RI:
                addf((RI[k + 1][j], RI[k + 1][j2], RI[k][j2], RI[k][j]), side)
    if caps:
        for k in (0, len(pts) - 1):
            if RI:
                for j in range(m):
                    j2 = (j + 1) % m
                    addf((RO[k][j], RI[k][j], RI[k][j2], RO[k][j2]), capf)
            else:
                addf(list(reversed(RO[k])) if k == 0 else RO[k], capf)
    for f in side:
        f.smooth = smooth
    for f in capf:
        f.smooth = False
    if smooth:
        rings = (RO, RI) if RI else (RO,)
        for k in (0, len(pts) - 1):
            for rr in rings:
                for j in range(m):
                    e = bm.edges.get((rr[k][j], rr[k][(j + 1) % m]))
                    if e:
                        e.smooth = False


def corner_arc(P, d1, d2, rb, steps):
    """P köşesinde d1 -> d2 yönleri arasında rb yarıçaplı yay noktaları."""
    d1 = d1.normalized()
    d2 = d2.normalized()
    c = max(-1.0, min(1.0, d1.dot(d2)))
    th = math.acos(c)
    if th < math.radians(0.5) or th > math.radians(178.0):
        return None
    T = rb * math.tan(th / 2)
    A = P - d1 * T
    n = d2 - d1 * c
    if n.length < 1e-9:
        return None
    n.normalize()
    C = A + n * rb
    pts = []
    for i in range(steps + 1):
        ph = th * i / steps
        pts.append(C + (-n * math.cos(ph) + d1 * math.sin(ph)) * rb)
    return pts, T


def fillet_path(pts, rb, steps=8):
    pts = clean_points(pts)
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d1, d2 = b - a, c - b
        l1, l2 = d1.length, d2.length
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        d1 = d1 / l1
        d2 = d2 / l2
        th = d1.angle(d2)
        if th < 1e-3 or th > math.radians(178):
            out.append(b)
            continue
        r = rb
        lim = 0.49 * min(l1, l2)
        if r * math.tan(th / 2) > lim:
            r = lim / math.tan(th / 2)
        arc = corner_arc(b, d1, d2, r, steps)
        if arc:
            out.extend(arc[0])
        else:
            out.append(b)
    out.append(pts[-1])
    return out


class MB:
    """Basit mesh kurucu: birden çok ilkel şekli tek bir mesh'te toplar."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def _finish(self, verts, mat, smooth):
        idx = self.mi(mat)
        faces = set()
        for v in verts:
            faces.update(v.link_faces)
        for f in faces:
            f.material_index = idx
            f.smooth = bool(smooth and len(f.verts) <= 4)
        if smooth:
            for v in verts:
                for e in v.link_edges:
                    lf = e.link_faces
                    if len(lf) == 2 and lf[0].smooth != lf[1].smooth:
                        e.smooth = False

    def box(self, c, size, mat, rot=None):
        M = Matrix.Translation(Vector(c))
        if rot is not None:
            M = M @ rot.to_matrix().to_4x4()
        M = M @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self._finish(r['verts'], mat, False)

    def cyl(self, c, r, depth, mat, axis=(0, 0, 1), seg=24, r2=None, scale=(1, 1),
            smooth=True, caps=True):
        ax = Vector(axis).normalized()
        q = ZV.rotation_difference(ax)
        M = (Matrix.Translation(Vector(c)) @ q.to_matrix().to_4x4()
             @ Matrix.Diagonal((scale[0], scale[1], 1.0, 1.0)))
        res = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=seg,
                                    radius1=r, radius2=(r if r2 is None else r2),
                                    depth=depth, matrix=M)
        self._finish(res['verts'], mat, smooth)

    def sphere(self, c, r, mat, seg=16, scale=(1, 1, 1)):
        M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(4, seg // 2),
                                        radius=r, matrix=M)
        idx = self.mi(mat)
        fs = set()
        for v in res['verts']:
            fs.update(v.link_faces)
        for f in fs:
            f.material_index = idx
            f.smooth = True

    def tube(self, pts, R, Ri, mat, seg=24, scales=None, caps=True):
        outer = circle_profile(R, seg)
        inner = circle_profile(Ri, seg) if (Ri and Ri > 1e-6) else None
        sweep(self.bm, [Vector(p) for p in pts], outer, inner, self.mi(mat), True, scales, caps)

    def rod(self, pts, R, mat, seg=16):
        self.tube(pts, R, 0, mat, seg)

    def tray(self, c, w, d, h, wall, mat):
        """Üstü açık kutu (lavabo, tekne, küvet). c = alt merkez."""
        c = Vector(c)
        bm = self.bm
        x0, x1 = c.x - w / 2, c.x + w / 2
        y0, y1 = c.y - d / 2, c.y + d / 2
        z0, z1 = c.z, c.z + h
        a0, a1, b0, b1, zi = x0 + wall, x1 - wall, y0 + wall, y1 - wall, z0 + wall

        def q(xa, xb, ya, yb, z):
            return [bm.verts.new((xa, ya, z)), bm.verts.new((xb, ya, z)),
                    bm.verts.new((xb, yb, z)), bm.verts.new((xa, yb, z))]
        ob, ot = q(x0, x1, y0, y1, z0), q(x0, x1, y0, y1, z1)
        it, ib = q(a0, a1, b0, b1, z1), q(a0, a1, b0, b1, zi)
        fs = [bm.faces.new(list(reversed(ob)))]
        for i in range(4):
            j = (i + 1) % 4
            fs.append(bm.faces.new((ob[i], ob[j], ot[j], ot[i])))
            fs.append(bm.faces.new((ot[i], ot[j], it[j], it[i])))
            fs.append(bm.faces.new((it[i], it[j], ib[j], ib[i])))
        fs.append(bm.faces.new(ib))
        idx = self.mi(mat)
        for f in fs:
            f.material_index = idx
            f.smooth = False


def mb_mesh(mb, name):
    bm = mb.bm
    if bm.faces:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for n in mb.mats:
        me.materials.append(get_mat(n))
    if hasattr(me, "use_auto_smooth"):          # Blender < 4.1
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.pi
    me.update()
    return me


COLL_NAMES = {'SU': "Su Tesisatı", 'ELEC': "Elektrik Tesisatı"}


def get_coll(sistem):
    sc = bpy.context.scene
    root = bpy.data.collections.get("Tesisat")
    if root is None:
        root = bpy.data.collections.new("Tesisat")
    if root not in sc.collection.children_recursive and root != sc.collection:
        sc.collection.children.link(root)
    nm = COLL_NAMES.get(sistem, "Tesisat Diğer")
    ch = bpy.data.collections.get(nm)
    if ch is None:
        ch = bpy.data.collections.new(nm)
        try:
            ch.color_tag = 'COLOR_05' if sistem == 'SU' else 'COLOR_03'
        except Exception:
            pass
    if ch.name not in root.children:
        root.children.link(ch)
    return ch


def new_object(name, me, sistem):
    ob = bpy.data.objects.new(name, me)
    get_coll(sistem).objects.link(ob)
    return ob


def remove_object(ob):
    if ob is None:
        return
    try:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    except ReferenceError:
        pass


def swap_mesh(ob, me):
    old = ob.data
    ob.data = me
    if old is not None and old.users == 0:
        bpy.data.meshes.remove(old)


# ---------------------------------------------------------------- portlar ----
def set_ports(ob, ports):
    if not ports:
        if "ts_ports" in ob:
            del ob["ts_ports"]
        return
    flat = []
    for p, d in ports:
        d = Vector(d)
        if d.length > 0:
            d.normalize()
        flat += [p[0], p[1], p[2], d[0], d[1], d[2]]
    ob["ts_ports"] = flat


def read_ports_local(ob):
    if "ts_ports" not in ob:
        return []
    a = list(ob["ts_ports"])
    return [(Vector(a[i:i + 3]), Vector(a[i + 3:i + 6])) for i in range(0, len(a) - 5, 6)]


def gather_ports(exclude):
    res = []
    for ob in bpy.context.scene.objects:
        if ob in exclude or "ts_ports" not in ob:
            continue
        try:
            if not ob.visible_get():
                continue
        except Exception:
            pass
        M = ob.matrix_world
        R3 = M.to_3x3()
        for p, d in read_ports_local(ob):
            dw = R3 @ d
            if dw.length > 0:
                dw.normalize()
            res.append((M @ p, dw, ob))
    return res


def nearest_port(ports, region, rv3d, mx, my, maxpx):
    best, bd = None, maxpx
    for item in ports:
        q = view3d_utils.location_3d_to_region_2d(region, rv3d, item[0])
        if q is None:
            continue
        dist = math.hypot(q.x - mx, q.y - my)
        if dist < bd:
            bd, best = dist, item
    return best


def raycast_scene(context, o, d, exclude):
    dg = context.evaluated_depsgraph_get()
    best, bd = None, 1e30
    for ob in context.visible_objects:
        if ob.type != 'MESH' or ob in exclude:
            continue
        mw = ob.matrix_world
        try:
            inv = mw.inverted()
        except ValueError:
            continue
        lo = inv @ o
        ld = inv.to_3x3() @ d
        if ld.length == 0:
            continue
        ld.normalize()
        try:
            ok, loc, nor, _ = ob.ray_cast(lo, ld, depsgraph=dg)
        except Exception:
            continue
        if ok:
            wl = mw @ loc
            dist = (wl - o).length
            if dist < bd:
                bd = dist
                best = (wl, (inv.transposed().to_3x3() @ nor).normalized())
    return best


# =============================================================================
#  PROFİL (HAT KESİTİ)
# =============================================================================
def current_profile(s, sistem):
    if sistem == 'SU':
        D = max(s.su_cap, 0.002)
        R = D / 2
        t = min(max(s.su_et, 0.0), R * 0.95)
        return dict(prof='CIRCLE', R=R, t=t, size=D, cable=False,
                    mat=pipe_mat_name(s.su_hat, s.su_malzeme),
                    label=f"{MALZ_LABEL[s.su_malzeme]} Ø{fmt_mm(D)} mm - {HAT_LABEL[s.su_hat]}")
    h = s.el_hat
    if h in ('SPIRAL', 'PVC_BORU'):
        D = float(s.el_boru_olcu) / 1000.0
        return dict(prof='CIRCLE', R=D / 2, t=max(D * 0.08, 0.0008), size=D, cable=False,
                    mat="TS_Spiral" if h == 'SPIRAL' else "TS_PVC_Elek",
                    label=f"{ELEC_LABEL[h]} Ø{fmt_mm(D)} mm")
    if h == 'NYM':
        D = NYM_D.get(s.el_nym, 10.5) / 1000.0
        return dict(prof='CIRCLE', R=D / 2, t=0.0, size=D, cable=True, mat="TS_Kablo_NYM",
                    label=f"NYM Kablo {s.el_nym.replace('.', ',')} mm²")
    if h.startswith('NYA'):
        D = NYA_D.get(s.el_nya, 3.6) / 1000.0
        mats = {'NYA_FAZ': "TS_Kablo_Faz", 'NYA_FAZ2': "TS_Kablo_Faz2",
                'NYA_NOTR': "TS_Kablo_Notr", 'NYA_TOPRAK': "TS_Kablo_Toprak"}
        return dict(prof='CIRCLE', R=D / 2, t=0.0, size=D, cable=True, mat=mats[h],
                    label=f"{ELEC_LABEL[h]} {s.el_nya.replace('.', ',')} mm²")
    if h == 'CAT6':
        return dict(prof='CIRCLE', R=0.0031, t=0.0, size=0.0062, cable=True,
                    mat="TS_Kablo_CAT6", label="CAT6 Data Kablosu")
    if h == 'KOAKS':
        return dict(prof='CIRCLE', R=0.0034, t=0.0, size=0.0068, cable=True,
                    mat="TS_Kablo_Koaks", label="Koaksiyel TV Kablosu")
    if h == 'KANAL':
        w, hh = [float(x) / 1000.0 for x in s.el_kanal.split('x')]
        return dict(prof='RECT', w=w, h=hh, t=0.0012, size=max(w, hh), cable=False,
                    mat="TS_Kanal", label=f"Kablo Kanalı {s.el_kanal} mm")
    w, hh = [float(x) / 1000.0 for x in s.el_tava.split('x')]
    return dict(prof='U', w=w, h=hh, t=0.0015, size=max(w, hh), cable=False,
                mat="TS_Tava", label=f"Kablo Tavası {s.el_tava} mm")


def profile_polys(pd, seg, fit=False):
    p = pd['prof']
    if p == 'CIRCLE':
        R, t = pd['R'], pd['t']
        if pd['size'] < 0.012:
            seg = max(8, seg // 2)
        Ro = R + max(t, R * 0.15) if (fit and t > 0) else R
        Ri = R - t if t > 1e-6 else 0.0
        return circle_profile(Ro, seg), (circle_profile(Ri, seg) if Ri > 1e-6 else None), True
    if p == 'RECT':
        w, h, t = pd['w'], pd['h'], pd['t']
        return rect_profile(w, h), rect_profile(w - 2 * t, h - 2 * t), False
    return u_profile(pd['w'], pd['h'], pd['t']), None, False


def path_mesh(name, local_pts, pd, seg, fit=False):
    mb = MB()
    outer, inner, smooth = profile_polys(pd, seg, fit)
    sweep(mb.bm, local_pts, outer, inner, mb.mi(pd['mat']), smooth)
    return mb_mesh(mb, name)


def path_length(pts):
    return sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))


def create_path_obj(name, pts_w, pd, sistem, kind, seg, nominal_len=None, fit=False,
                    port_a=True, port_b=True):
    pts_w = clean_points(pts_w)
    org = pts_w[0].copy()
    loc = [p - org for p in pts_w]
    me = path_mesh(name, loc, pd, seg, fit)
    ob = new_object(name, me, sistem)
    ob.location = org
    ob["ts_kind"] = kind
    ob["ts_sistem"] = sistem
    ob["ts_label"] = pd['label']
    ob["ts_fit"] = bool(fit)
    ob["ts_cable"] = bool(pd.get('cable', False))
    ob["ts_path"] = [c for p in loc for c in p]
    ob["ts_len"] = float(nominal_len if nominal_len is not None else path_length(loc))
    ports = []
    if kind == 'PIPE' and len(loc) >= 2:
        if port_a:
            ports.append((loc[0], loc[0] - loc[1]))
        if port_b:
            ports.append((loc[-1], loc[-1] - loc[-2]))
    set_ports(ob, ports)
    return ob


# =============================================================================
#  ELEMAN (PARÇA) ÜRETİCİLERİ  — her fonksiyon port listesi döndürür
# =============================================================================
EB = "TS_Elek_Beyaz"
KR = "TS_Krom"
PR = "TS_Pirinc"
PO = "TS_Porselen"


def su_dims(s):
    D = max(s.su_cap, 0.004)
    R = D / 2
    t = min(max(s.su_et, 0.0005), R * 0.9)
    Ri = R - t
    Ro = R + max(t, R * 0.18)
    Ls = max(D * 0.9, 0.015)
    return D, R, Ri, Ro, Ls, pipe_mat_name(s.su_hat, s.su_malzeme)


def _dirsek(mb, s, deg):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    th = math.radians(deg)
    d1 = XV.copy()
    d2 = V(math.cos(th), math.sin(th), 0)
    rb = max(D * 1.0, Ro * 1.1)
    pts, T = corner_arc(V(0, 0, 0), d1, d2, rb, max(6, int(deg / 6)))
    full = [pts[0] - d1 * Ls] + pts + [pts[-1] + d2 * Ls]
    mb.tube(full, Ro, Ri, mat, s.segment)
    return [(full[0], -d1), (full[-1], d2)]


def e_dirsek90(mb, s): return _dirsek(mb, s, 90)
def e_dirsek45(mb, s): return _dirsek(mb, s, 45)


def e_te(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    L = max(1.4 * D, Ro * 2 + Ls)
    mb.tube([V(-L, 0, 0), V(L, 0, 0)], Ro, Ri, mat, s.segment)
    mb.tube([V(0, 0, 0), V(0, L, 0)], Ro, Ri, mat, s.segment)
    return [(V(-L, 0, 0), -XV), (V(L, 0, 0), XV.copy()), (V(0, L, 0), YV.copy())]


def e_reduksiyon(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    L = max(1.6 * D, 0.03)
    k = 0.72
    mb.tube([V(-L, 0, 0), V(-L * 0.25, 0, 0), V(L * 0.25, 0, 0), V(L, 0, 0)], Ro, Ri, mat,
            s.segment, scales=[1, 1, k, k])
    return [(V(-L, 0, 0), -XV), (V(L, 0, 0), XV.copy())]


def e_manson(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    L = Ls * 1.3
    mb.tube([V(-L, 0, 0), V(L, 0, 0)], Ro, Ri, mat, s.segment)
    mb.tube([V(-L * 0.15, 0, 0), V(L * 0.15, 0, 0)], Ro * 1.06, Ri, mat, s.segment)
    return [(V(-L, 0, 0), -XV), (V(L, 0, 0), XV.copy())]


def e_tapa(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    L = Ls
    mb.cyl(V(-L / 2, 0, 0), Ro, L, mat, axis=(1, 0, 0), seg=s.segment)
    mb.sphere(V(0, 0, 0), Ro, mat, seg=s.segment, scale=(0.35, 1, 1))
    return [(V(-L, 0, 0), -XV)]


def e_rakor(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    L = Ls * 1.2
    mb.tube([V(-L * 1.6, 0, 0), V(L * 1.6, 0, 0)], Ro, Ri, PR, s.segment)
    mb.cyl(V(0, 0, 0), Ro * 1.45, L * 0.9, PR, axis=(1, 0, 0), seg=6, smooth=False)
    mb.cyl(V(-L * 0.9, 0, 0), Ro * 1.2, L * 0.5, PR, axis=(1, 0, 0), seg=6, smooth=False)
    return [(V(-L * 1.6, 0, 0), -XV), (V(L * 1.6, 0, 0), XV.copy())]


def e_vana(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    Rb = R * 1.7
    Lv = Rb + Ls * 1.3
    mb.sphere(V(0, 0, 0), Rb, PR, seg=s.segment)
    for sg in (-1, 1):
        mb.tube([V(sg * Rb * 0.6, 0, 0), V(sg * Lv, 0, 0)], Ro, Ri, PR, s.segment)
        mb.cyl(V(sg * (Lv - Ls * 0.5), 0, 0), Ro * 1.18, Ls * 0.8, PR, axis=(1, 0, 0), seg=6,
               smooth=False)
    mb.cyl(V(0, 0, Rb + R * 0.6), R * 0.35, R * 1.2, PR)
    mb.box(V(Rb * 1.2, 0, Rb + R * 1.25), (Rb * 3.0, R * 0.55, R * 0.35), "TS_Kirmizi")
    return [(V(-Lv, 0, 0), -XV), (V(Lv, 0, 0), XV.copy())]


def e_cekvalf(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    Lb = D * 1.3
    Rb = R * 1.55
    mb.cyl(V(0, 0, 0), Rb, 2 * Lb, PR, axis=(1, 0, 0), seg=s.segment)
    for sg in (-1, 1):
        mb.cyl(V(sg * (Lb + Ls / 2), 0, 0), Ro * 1.15, Ls, PR, axis=(1, 0, 0), seg=6, smooth=False)
    mb.cyl(V(0, 0, Rb * 1.05), Rb * 0.55, Rb * 0.6, PR)
    mb.box(V(-Rb * 0.25, 0, Rb * 1.42), (Rb * 0.6, Rb * 0.12, Rb * 0.08), "TS_Siyah")
    mb.cyl(V(Rb * 0.18, 0, Rb * 1.42), Rb * 0.18, Rb * 0.3, "TS_Siyah", axis=(1, 0, 0), r2=0.0,
           seg=12, smooth=False)
    L = Lb + Ls
    return [(V(-L, 0, 0), -XV), (V(L, 0, 0), XV.copy())]


def e_pislik(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    L = D * 1.6 + Ls
    mb.tube([V(-L, 0, 0), V(L, 0, 0)], Ro, Ri, PR, s.segment)
    a = V(0, 0, 0)
    b = V(D * 1.1, 0, -D * 1.1)
    mb.tube([a, b], Ro * 1.1, Ri, PR, s.segment)
    mb.cyl(b + V(D * 0.15, 0, -D * 0.15), Ro * 1.25, Ls * 0.7, PR, axis=(1, 0, -1), seg=6,
           smooth=False)
    return [(V(-L, 0, 0), -XV), (V(L, 0, 0), XV.copy())]


def e_kollektor(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    N = max(2, s.kollektor_cikis)
    sp = max(D * 2.6, 0.045)
    Rk = max(Ro * 1.35, R * 1.6)
    Lk = sp * (N + 1)
    mb.tube([V(0, 0, 0), V(Lk, 0, 0)], Rk, Rk * 0.8, PR, s.segment)
    mb.cyl(V(Lk + Rk * 0.25, 0, 0), Rk * 1.1, Rk * 0.5, PR, axis=(1, 0, 0), seg=6, smooth=False)
    ports = [(V(0, 0, 0), -XV)]
    out = sp * 1.2
    cap = "TS_Kirmizi" if s.su_hat in ('SICAK', 'ISIT_G', 'SIRK') else "TS_Mavi"
    for i in range(N):
        x = sp * (i + 1)
        mb.tube([V(x, 0, 0), V(x, 0, -out)], Ro, Ri, PR, s.segment)
        mb.cyl(V(x, 0, Rk + R * 0.6), R * 0.9, R * 1.2, cap)
        mb.cyl(V(x, 0, -out + Ls * 0.4), Ro * 1.2, Ls * 0.8, PR, seg=6, smooth=False)
        ports.append((V(x, 0, -out), -ZV))
    return ports


def e_sayac(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    Rm = max(D * 1.6, 0.04)
    H = Rm
    mb.cyl(V(0, 0, 0), Rm, H, PR, seg=s.segment)
    mb.cyl(V(0, 0, H / 2 + Rm * 0.08), Rm * 0.92, Rm * 0.16, "TS_Mavi", seg=s.segment)
    mb.cyl(V(0, 0, H / 2 + Rm * 0.17), Rm * 0.75, Rm * 0.03, "TS_Cam", seg=s.segment)
    L = Rm + Ls * 1.4
    for sg in (-1, 1):
        mb.tube([V(sg * Rm * 0.8, 0, 0), V(sg * L, 0, 0)], Ro, Ri, PR, s.segment)
        mb.cyl(V(sg * (Rm + Ls * 0.9), 0, 0), Ro * 1.25, Ls * 0.9, PR, axis=(1, 0, 0), seg=6,
               smooth=False)
    return [(V(-L, 0, 0), -XV), (V(L, 0, 0), XV.copy())]


def e_pompa(mb, s):
    D, R, Ri, Ro, Ls, mat = su_dims(s)
    Rb = max(R * 2.2, 0.035)
    Lp = max(D * 2.5, Rb * 2.0)
    mb.tube([V(-Lp, 0, 0), V(Lp, 0, 0)], Ro, Ri, "TS_Gri", s.segment)
    mb.cyl(V(0, 0, 0), Rb, Rb * 1.3, "TS_Gri", axis=(0, 1, 0), seg=s.segment)
    mb.cyl(V(0, -Rb * 1.55, 0), Rb * 0.8, Rb * 1.8, "TS_Kirmizi", axis=(0, 1, 0), seg=s.segment)
    mb.box(V(0, -Rb * 1.4, Rb * 0.95), (Rb * 0.9, Rb * 0.9, Rb * 0.5), "TS_Koyu")
    for sg in (-1, 1):
        mb.cyl(V(sg * (Lp - Ls * 0.4), 0, 0), Ro * 1.25, Ls * 0.8, PR, axis=(1, 0, 0), seg=6,
               smooth=False)
    return [(V(-Lp, 0, 0), -XV), (V(Lp, 0, 0), XV.copy())]


# ---------------------------------------------------- vitrifiye & armatür ----
def batarya_geom(mb, b):
    mb.cyl(b + V(0, 0, 0.006), 0.028, 0.012, KR)
    mb.cyl(b + V(0, 0, 0.07), 0.021, 0.12, KR)
    mb.rod(fillet_path([b + V(0, 0, 0.11), b + V(0, 0, 0.17), b + V(0, -0.14, 0.17),
                        b + V(0, -0.14, 0.13)], 0.035), 0.011, KR)
    mb.box(b + V(0, 0.02, 0.142), (0.016, 0.07, 0.012), KR, rot=Euler((math.radians(-12), 0, 0)))


def e_batarya(mb, s):
    batarya_geom(mb, V(0, 0, 0))
    return []


def e_lavabo(mb, s):
    w, d, h, wall = 0.60, 0.46, 0.17, 0.025
    mb.tray(V(0, -d / 2 - 0.005, -h), w, d, h, wall, PO)
    mb.cyl(V(0, -d / 2, -h + wall + 0.0015), 0.022, 0.003, KR)
    return []


def e_eviye(mb, s):
    for sx in (-0.215, 0.215):
        mb.tray(V(sx, -0.25, -0.2), 0.42, 0.48, 0.2, 0.012, "TS_Krom")
        mb.cyl(V(sx, -0.25, -0.2 + 0.014), 0.04, 0.003, "TS_Koyu")
    batarya_geom(mb, V(0, -0.03, 0.0))
    return []


def e_klozet(mb, s):
    mb.cyl(V(0, -0.40, 0.18), 0.12, 0.36, PO, r2=0.17, scale=(1, 1.25), seg=32)
    mb.cyl(V(0, -0.42, 0.385), 0.18, 0.04, PO, scale=(1, 1.25), seg=32)
    mb.cyl(V(0, -0.43, 0.386), 0.12, 0.04, "TS_Koyu", scale=(0.95, 1.3), seg=32)
    mb.box(V(0, -0.09, 0.62), (0.38, 0.17, 0.40), PO)
    mb.cyl(V(0, -0.09, 0.825), 0.025, 0.01, KR)
    return []


def e_dus(mb, s):
    mb.tray(V(0, -0.45, 0), 0.9, 0.9, 0.06, 0.03, PO)
    mb.cyl(V(0, -0.45, 0.0315), 0.045, 0.003, KR)
    return []


def e_kuvet(mb, s):
    mb.tray(V(0, -0.375, 0), 1.7, 0.75, 0.56, 0.06, PO)
    mb.cyl(V(-0.7, -0.375, 0.0615), 0.03, 0.003, KR)
    return []


def e_suzgec(mb, s):
    mb.box(V(0, 0, 0.004), (0.15, 0.15, 0.008), KR)
    for i in range(-2, 3):
        mb.box(V(0, i * 0.022, 0.0085), (0.1, 0.008, 0.002), "TS_Koyu")
    mb.cyl(V(0, 0, -0.045), 0.055, 0.09, "TS_Gri")
    mb.tube([V(0, 0, -0.07), V(0.12, 0, -0.07)], 0.025, 0.022, "TS_Gri")
    return [(V(0.12, 0, -0.07), XV.copy())]


def e_sifon(mb, s):
    pts = [V(0, -0.25, 0.10), V(0, -0.25, -0.10), V(0, -0.16, -0.10), V(0, -0.16, 0.0),
           V(0, 0, 0)]
    mb.tube(fillet_path(pts, 0.035, 10), 0.0165, 0.0145, "TS_Beyaz")
    mb.cyl(V(0, -0.25, 0.085), 0.022, 0.03, "TS_Beyaz", seg=6, smooth=False)
    mb.cyl(V(0, -0.004, 0), 0.04, 0.008, KR, axis=(0, 1, 0))
    return [(V(0, -0.25, 0.10), ZV.copy()), (V(0, 0, 0), YV.copy())]


def e_duvar_batarya(mb, s):
    for sx in (-0.075, 0.075):
        mb.cyl(V(sx, -0.005, 0), 0.03, 0.01, KR, axis=(0, 1, 0))
        mb.rod([V(sx, 0, 0), V(sx, -0.07, 0)], 0.009, KR)
    mb.cyl(V(0, -0.075, 0), 0.024, 0.28, KR, axis=(1, 0, 0))
    for sx, c in ((-0.14, "TS_Kirmizi"), (0.14, "TS_Mavi")):
        mb.cyl(V(sx, -0.075, 0), 0.026, 0.03, KR, axis=(1, 0, 0))
        mb.cyl(V(sx * 1.11, -0.075, 0), 0.008, 0.004, c, axis=(1, 0, 0))
    mb.rod(fillet_path([V(0, -0.075, 0), V(0, -0.075, -0.05), V(0, -0.13, -0.06)], 0.02),
           0.012, KR)
    return []


def e_dus_seti(mb, s):
    mb.rod([V(0, -0.04, 0), V(0, -0.04, 0.9)], 0.011, KR)
    for z in (0.02, 0.88):
        mb.rod([V(0, 0, z), V(0, -0.04, z)], 0.009, KR)
        mb.cyl(V(0, -0.004, z), 0.022, 0.008, KR, axis=(0, 1, 0))
    mb.rod(fillet_path([V(0, -0.04, 0.9), V(0, -0.04, 1.0), V(0, -0.2, 1.05)], 0.05), 0.01, KR)
    mb.cyl(V(0, -0.24, 1.04), 0.1, 0.015, KR, axis=(0, -0.3, -1), seg=40)
    mb.cyl(V(0, -0.21, 0.5), 0.02, 0.2, KR, axis=(0, 0.2, 1))
    return []


def e_musluk(mb, s):
    mb.cyl(V(0, -0.005, 0), 0.028, 0.01, KR, axis=(0, 1, 0))
    mb.rod([V(0, 0, 0), V(0, -0.06, 0)], 0.012, KR)
    mb.cyl(V(0, -0.075, 0), 0.02, 0.04, KR, axis=(0, 1, 0))
    mb.box(V(0.02, -0.075, 0.028), (0.06, 0.012, 0.008), "TS_Kirmizi")
    mb.rod(fillet_path([V(0, -0.09, 0), V(0, -0.12, 0), V(0, -0.12, -0.05)], 0.02), 0.01, KR)
    return []


# ----------------------------------------------------- ısıtma & cihazlar ----
def e_termosifon(mb, s):
    mb.cyl(V(0, -0.26, 0.45), 0.24, 0.9, "TS_Beyaz", seg=40)
    mb.cyl(V(0, -0.5, 0.2), 0.03, 0.02, "TS_Koyu", axis=(0, 1, 0))
    mb.box(V(0, -0.01, 0.7), (0.3, 0.02, 0.04), "TS_Gri")
    ports = []
    for x, k in ((-0.06, 'SICAK'), (0.06, 'SOGUK')):
        mb.tube([V(x, -0.26, 0.0), V(x, -0.26, -0.1)], 0.011, 0.009, "TS_Hat_" + k)
        ports.append((V(x, -0.26, -0.1), -ZV))
    return ports


def e_kombi(mb, s):
    mb.box(V(0, -0.16, 0.36), (0.42, 0.32, 0.72), "TS_Beyaz")
    mb.box(V(0, -0.321, 0.14), (0.24, 0.004, 0.08), "TS_Koyu")
    mb.box(V(0, -0.3235, 0.15), (0.08, 0.002, 0.04), "TS_Cam")
    for x in (-0.08, 0.08):
        mb.cyl(V(x, -0.325, 0.13), 0.012, 0.006, "TS_AcikGri", axis=(0, 1, 0))
    mb.cyl(V(0, -0.16, 0.76), 0.05, 0.08, "TS_AcikGri")
    ports = []
    for x, k in ((-0.14, 'ISIT_G'), (-0.07, 'SICAK'), (0.0, 'GAZ'), (0.07, 'SOGUK'),
                 (0.14, 'ISIT_D')):
        mb.tube([V(x, -0.1, 0.0), V(x, -0.1, -0.12)], 0.011, 0.009, "TS_Hat_" + k)
        ports.append((V(x, -0.1, -0.12), -ZV))
    return ports


def e_radyator(mb, s):
    L = max(0.3, s.radyator_boy)
    H = max(0.2, s.radyator_yukseklik)
    for y in (-0.045, -0.085):
        mb.box(V(0, y, H / 2), (L, 0.022, H), "TS_Beyaz")
    n = int(L / 0.05)
    for i in range(n):
        x = -L / 2 + 0.025 + i * 0.05
        mb.box(V(x, -0.0975, H / 2), (0.02, 0.004, H * 0.94), "TS_Beyaz")
    mb.box(V(0, -0.065, H + 0.004), (L, 0.06, 0.008), "TS_AcikGri")
    for x in (-L * 0.35, L * 0.35):
        mb.box(V(x, -0.015, H * 0.8), (0.04, 0.03, 0.02), "TS_Gri")
    xl, xr = -L / 2 - 0.05, L / 2 + 0.05
    mb.cyl(V(-L / 2 - 0.025, -0.065, 0.04), 0.013, 0.05, KR, axis=(1, 0, 0))
    mb.cyl(V(xl, -0.065, 0.085), 0.024, 0.07, "TS_Beyaz")
    mb.cyl(V(L / 2 + 0.025, -0.065, 0.04), 0.013, 0.05, KR, axis=(1, 0, 0))
    mb.cyl(V(xr, -0.065, 0.055), 0.012, 0.03, KR)
    ports = []
    for x, k in ((xl, 'ISIT_G'), (xr, 'ISIT_D')):
        mb.tube([V(x, -0.065, 0.04), V(x, -0.065, -0.12)], 0.009, 0.007, "TS_Hat_" + k)
        ports.append((V(x, -0.065, -0.12), -ZV))
    return ports


def e_genlesme(mb, s):
    mb.cyl(V(0, -0.16, 0.25), 0.14, 0.35, "TS_Kirmizi", seg=32)
    mb.sphere(V(0, -0.16, 0.425), 0.14, "TS_Kirmizi", seg=32, scale=(1, 1, 0.25))
    mb.sphere(V(0, -0.16, 0.075), 0.14, "TS_Kirmizi", seg=32, scale=(1, 1, 0.25))
    mb.box(V(0, -0.01, 0.3), (0.12, 0.02, 0.15), "TS_Gri")
    mb.tube([V(0, -0.16, 0.04), V(0, -0.16, -0.08)], 0.01, 0.008, "TS_Hat_ISIT_D")
    return [(V(0, -0.16, -0.08), -ZV)]


# ------------------------------------------------------------- elektrik ----
def plate(mb, w, h, th=0.009, mat=EB):
    mb.box(V(0, -th / 2, 0), (w, th, h), mat)
    return -th


def priz_face(mb, x, f):
    mb.cyl(V(x, f - 0.0012, 0), 0.0235, 0.0024, "TS_AcikGri", axis=(0, 1, 0), seg=32)
    for sx in (-0.0095, 0.0095):
        mb.cyl(V(x + sx, f - 0.0026, 0), 0.0024, 0.0012, "TS_Siyah", axis=(0, 1, 0), seg=12)
    for sz in (-0.019, 0.019):
        mb.box(V(x, f - 0.0026, sz), (0.008, 0.0012, 0.003), KR)


def e_priz(mb, s):
    priz_face(mb, 0, plate(mb, 0.082, 0.082))
    return []


def e_priz_cift(mb, s):
    f = plate(mb, 0.152, 0.082)
    for x in (-0.0355, 0.0355):
        priz_face(mb, x, f)
    return []


def e_priz_nemli(mb, s):
    f = plate(mb, 0.086, 0.1, 0.012, "TS_Elek_Gri")
    priz_face(mb, 0, f)
    mb.box(V(0, f - 0.02, 0.004), (0.076, 0.004, 0.084), "TS_Cam",
           rot=Euler((math.radians(-6), 0, 0)))
    return []


def e_priz_usb(mb, s):
    f = plate(mb, 0.082, 0.082)
    for z in (-0.012, 0.012):
        mb.box(V(0, f - 0.001, z), (0.014, 0.002, 0.006), "TS_Siyah")
    mb.sphere(V(0.025, f, 0.025), 0.002, "TS_Isik_Yesil", seg=8)
    return []


def rocker(mb, x, w, f):
    mb.box(V(x, f - 0.001, 0), (w + 0.006, 0.002, 0.061), "TS_AcikGri")
    mb.box(V(x, f - 0.004, 0), (w, 0.006, 0.055), EB, rot=Euler((math.radians(4), 0, 0)))


def e_anahtar(mb, s):
    rocker(mb, 0, 0.05, plate(mb, 0.082, 0.082))
    return []


def e_anahtar_cift(mb, s):
    f = plate(mb, 0.082, 0.082)
    for x in (-0.0127, 0.0127):
        rocker(mb, x, 0.023, f)
    return []


def e_vavien(mb, s):
    f = plate(mb, 0.082, 0.082)
    rocker(mb, 0, 0.05, f)
    for z in (-0.015, 0.015):
        mb.box(V(0, f - 0.0075, z), (0.012, 0.001, 0.002), "TS_Koyu")
    return []


def e_dimmer(mb, s):
    f = plate(mb, 0.082, 0.082)
    mb.cyl(V(0, f - 0.006, 0), 0.018, 0.012, EB, axis=(0, 1, 0), seg=32)
    return []


def e_tv(mb, s):
    f = plate(mb, 0.082, 0.082)
    mb.cyl(V(-0.018, f - 0.003, 0), 0.0055, 0.006, KR, axis=(0, 1, 0))
    for z in (-0.012, 0.012):
        mb.box(V(0.016, f - 0.0015, z), (0.0135, 0.003, 0.0115), "TS_Siyah")
    return []


def e_zil(mb, s):
    f = plate(mb, 0.06, 0.08)
    mb.cyl(V(0, f - 0.003, 0.008), 0.012, 0.006, "TS_Sari", axis=(0, 1, 0), seg=24)
    return []


def e_diafon(mb, s):
    mb.box(V(0, -0.0125, 0), (0.12, 0.025, 0.2), EB)
    mb.box(V(0, -0.0255, 0.04), (0.085, 0.002, 0.065), "TS_Siyah")
    for x in (-0.03, 0, 0.03):
        mb.cyl(V(x, -0.027, -0.05), 0.008, 0.004, "TS_AcikGri", axis=(0, 1, 0))
    return []


def e_buat(mb, s):
    mb.cyl(V(0, -0.019, 0), 0.042, 0.038, "TS_Elek_Gri", axis=(0, 1, 0), seg=32)
    mb.cyl(V(0, -0.04, 0), 0.044, 0.004, EB, axis=(0, 1, 0), seg=32)
    ports = []
    for k in range(4):
        a = k * math.pi / 2
        dv = V(math.cos(a), 0, math.sin(a))
        mb.cyl(V(0, -0.019, 0) + dv * 0.046, 0.008, 0.012, "TS_Koyu", axis=dv, seg=12)
        ports.append((V(0, -0.019, 0) + dv * 0.052, dv))
    return ports


def e_buat_kare(mb, s):
    mb.box(V(0, -0.025, 0), (0.1, 0.05, 0.1), "TS_Elek_Gri")
    mb.box(V(0, -0.052, 0), (0.104, 0.004, 0.104), EB)
    ports = []
    for dv in (XV, -XV, ZV, -ZV):
        mb.cyl(V(0, -0.025, 0) + dv * 0.054, 0.008, 0.008, "TS_Koyu", axis=dv, seg=12)
        ports.append((V(0, -0.025, 0) + dv * 0.058, dv.copy()))
    return ports


def e_gomme(mb, s):
    mb.tube([V(0, 0, 0), V(0, 0.045, 0)], 0.034, 0.031, "TS_Turuncu", 32)
    mb.cyl(V(0, 0.0445, 0), 0.034, 0.001, "TS_Turuncu", axis=(0, 1, 0), seg=32)
    for x in (-0.036, 0.036):
        mb.box(V(x, 0.002, 0), (0.008, 0.004, 0.012), "TS_Turuncu")
    return []


def e_pano(mb, s):
    N = max(4, s.pano_modul)
    W = N * 0.018 + 0.08
    H, D = 0.30, 0.10
    mb.box(V(0, -D / 2, 0), (W, D, H), EB)
    mb.box(V(0, -D - 0.002, 0), (W - 0.02, 0.004, H - 0.02), "TS_AcikGri")
    mb.box(V(0, -D - 0.004, 0), (N * 0.018 + 0.01, 0.004, 0.1), "TS_Koyu")
    x0 = -N * 0.018 / 2 + 0.009
    for i in range(N):
        x = x0 + i * 0.018
        mb.box(V(x, -D - 0.012, 0), (0.0172, 0.014, 0.085), EB)
        mb.box(V(x, -D - 0.021, 0.005), (0.007, 0.006, 0.018),
               "TS_Mavi" if i < 2 else "TS_Siyah")
    mb.cyl(V(x0 + 0.009, -D - 0.0195, -0.025), 0.004, 0.003, "TS_Sari", axis=(0, 1, 0), seg=12)
    return []


def e_elsayac(mb, s):
    mb.box(V(0, -0.035, 0), (0.13, 0.07, 0.22), "TS_AcikGri")
    mb.box(V(0, -0.0705, 0.05), (0.07, 0.002, 0.025), "TS_Siyah")
    mb.sphere(V(0.045, -0.071, 0.05), 0.003, "TS_Kirmizi", seg=8)
    mb.box(V(0, -0.04, -0.125), (0.13, 0.06, 0.04), "TS_Gri")
    return []


def e_topraklama(mb, s):
    mb.rod([V(0, 0, 0.05), V(0, 0, -1.5)], 0.008, "TS_Bakir")
    mb.cyl(V(0, 0, -1.52), 0.008, 0.04, "TS_Bakir", r2=0.0)
    mb.box(V(0, 0, 0.02), (0.04, 0.03, 0.03), PR)
    return [(V(0, 0, 0.05), ZV.copy())]


def e_tavan(mb, s):
    mb.cyl(V(0, 0, -0.025), 0.16, 0.05, EB, seg=40)
    mb.cyl(V(0, 0, -0.052), 0.145, 0.004, "TS_Isik", seg=40)
    return []


def e_avize(mb, s):
    mb.cyl(V(0, 0, -0.01), 0.06, 0.02, EB, seg=32)
    mb.rod([V(0, 0, -0.02), V(0, 0, -0.5)], 0.004, "TS_Koyu")
    mb.cyl(V(0, 0, -0.6), 0.22, 0.2, EB, r2=0.06, seg=40, caps=False)
    mb.sphere(V(0, 0, -0.62), 0.05, "TS_Isik", seg=16)
    return []


def e_spot(mb, s):
    mb.cyl(V(0, 0, -0.003), 0.045, 0.006, KR, seg=32)
    mb.cyl(V(0, 0, -0.0065), 0.032, 0.002, "TS_Isik", seg=32)
    return []


def e_panel(mb, s):
    mb.box(V(0, 0, -0.006), (0.6, 0.6, 0.012), EB)
    mb.box(V(0, 0, -0.0125), (0.57, 0.57, 0.002), "TS_Isik")
    return []


def e_lineer(mb, s):
    mb.box(V(0, 0, -0.025), (1.2, 0.07, 0.05), EB)
    mb.box(V(0, 0, -0.051), (1.16, 0.05, 0.003), "TS_Isik")
    return []


def e_aplik(mb, s):
    mb.cyl(V(0, -0.006, 0), 0.055, 0.012, EB, axis=(0, 1, 0), seg=32)
    mb.rod(fillet_path([V(0, -0.012, 0), V(0, -0.1, 0), V(0, -0.12, 0.05)], 0.03), 0.006, KR)
    mb.cyl(V(0, -0.12, 0.1), 0.05, 0.12, EB, r2=0.09, seg=32, caps=False)
    mb.sphere(V(0, -0.12, 0.08), 0.03, "TS_Isik", seg=12)
    return []


def e_acil(mb, s):
    mb.box(V(0, -0.025, 0), (0.32, 0.05, 0.11), EB)
    mb.box(V(0, -0.0505, 0), (0.26, 0.002, 0.06), "TS_Isik_Yesil")
    return []


def e_sensor(mb, s):
    mb.cyl(V(0, 0, -0.01), 0.05, 0.02, EB, seg=32)
    mb.sphere(V(0, 0, -0.02), 0.035, "TS_AcikGri", seg=16, scale=(1, 1, 0.8))
    return []


def e_duman(mb, s):
    mb.cyl(V(0, 0, -0.0175), 0.055, 0.035, EB, seg=32)
    mb.cyl(V(0, 0, -0.036), 0.035, 0.003, "TS_AcikGri", seg=32)
    mb.sphere(V(0.03, 0, -0.036), 0.003, "TS_Kirmizi", seg=8)
    return []


# =============================================================================
#  ELEMAN KAYDI
# =============================================================================
ELEMS = {}
CATS = []          # [(sistem, kategori, [eid,...])]


def _cat(sistem, name):
    for c in CATS:
        if c[0] == sistem and c[1] == name:
            return c[2]
    lst = []
    CATS.append((sistem, name, lst))
    return lst


def E(eid, label, sis, cat, mount, h, fn, icon='MESH_CUBE', sized=False):
    """mount: FREE (kot düzlemi), WALL (duvar), CEIL (tavan), FLOOR (zemin/yüzey)
       h    : varsayılan montaj yüksekliği (m) | 'KOT' | 'TAVAN'"""
    ELEMS[eid] = dict(label=label, sis=sis, mount=mount, h=h, fn=fn, icon=icon, sized=sized)
    _cat(sis, cat).append(eid)


# --- Su: bağlantı parçaları
C1 = "Bağlantı Parçaları"
E('dirsek90', "Dirsek 90°", 'SU', C1, 'FREE', 'KOT', e_dirsek90, 'MESH_TORUS', True)
E('dirsek45', "Dirsek 45°", 'SU', C1, 'FREE', 'KOT', e_dirsek45, 'MESH_TORUS', True)
E('te', "T Parçası (TE)", 'SU', C1, 'FREE', 'KOT', e_te, 'MESH_CYLINDER', True)
E('reduksiyon', "Redüksiyon", 'SU', C1, 'FREE', 'KOT', e_reduksiyon, 'MESH_CONE', True)
E('manson', "Manşon", 'SU', C1, 'FREE', 'KOT', e_manson, 'MESH_CYLINDER', True)
E('tapa', "Kör Tapa", 'SU', C1, 'FREE', 'KOT', e_tapa, 'MESH_CIRCLE', True)
E('rakor', "Rakor", 'SU', C1, 'FREE', 'KOT', e_rakor, 'MESH_CYLINDER', True)
E('kollektor', "Kollektör", 'SU', C1, 'FREE', 'KOT', e_kollektor, 'MESH_GRID', True)
# --- Su: vana & ekipman
C2 = "Vana & Ekipman"
E('vana', "Küresel Vana", 'SU', C2, 'FREE', 'KOT', e_vana, 'MESH_UVSPHERE', True)
E('cekvalf', "Çekvalf", 'SU', C2, 'FREE', 'KOT', e_cekvalf, 'TRIA_RIGHT', True)
E('pislik', "Pislik Tutucu (Y)", 'SU', C2, 'FREE', 'KOT', e_pislik, 'FILTER', True)
E('sayac', "Su Sayacı", 'SU', C2, 'FREE', 'KOT', e_sayac, 'TIME', True)
E('pompa', "Sirkülasyon Pompası", 'SU', C2, 'FREE', 'KOT', e_pompa, 'MOD_SCREW', True)
# --- Su: vitrifiye
C3 = "Vitrifiye & Armatür"
E('lavabo', "Lavabo", 'SU', C3, 'WALL', 0.85, e_lavabo, 'MESH_CUBE')
E('eviye', "Eviye (çift göz)", 'SU', C3, 'WALL', 0.90, e_eviye, 'MESH_CUBE')
E('klozet', "Klozet + Rezervuar", 'SU', C3, 'WALL', 0.0, e_klozet, 'MESH_CUBE')
E('dus', "Duş Teknesi 90x90", 'SU', C3, 'FLOOR', 0.0, e_dus, 'MESH_PLANE')
E('kuvet', "Küvet 170x75", 'SU', C3, 'WALL', 0.0, e_kuvet, 'MESH_CUBE')
E('suzgec', "Yer Süzgeci", 'SU', C3, 'FLOOR', 0.0, e_suzgec, 'MESH_GRID')
E('sifon', "Lavabo Sifonu", 'SU', C3, 'WALL', 0.50, e_sifon, 'MOD_SCREW')
E('batarya', "Lavabo Bataryası", 'SU', C3, 'FLOOR', 0.85, e_batarya, 'MOD_FLUIDSIM')
E('duvar_batarya', "Duvar (Banyo) Bataryası", 'SU', C3, 'WALL', 1.10, e_duvar_batarya, 'MOD_FLUIDSIM')
E('dus_seti', "Duş Seti", 'SU', C3, 'WALL', 1.00, e_dus_seti, 'MOD_FLUIDSIM')
E('musluk', "Musluk (Çamaşır/Bahçe)", 'SU', C3, 'WALL', 0.80, e_musluk, 'MOD_FLUIDSIM')
# --- Su: ısıtma
C4 = "Isıtma & Cihazlar"
E('kombi', "Kombi", 'SU', C4, 'WALL', 1.30, e_kombi, 'MESH_CUBE')
E('termosifon', "Termosifon", 'SU', C4, 'WALL', 1.20, e_termosifon, 'MESH_CYLINDER')
E('radyator', "Panel Radyatör", 'SU', C4, 'WALL', 0.12, e_radyator, 'ALIGN_JUSTIFY')
E('genlesme', "Genleşme Tankı", 'SU', C4, 'WALL', 1.40, e_genlesme, 'MESH_CAPSULE')

# --- Elektrik
C5 = "Priz & Anahtar"
E('priz', "Topraklı Priz", 'ELEC', C5, 'WALL', 0.40, e_priz, 'PLUGIN')
E('priz_cift', "İkili Priz", 'ELEC', C5, 'WALL', 0.40, e_priz_cift, 'PLUGIN')
E('priz_nemli', "Etanj (Nemli Yer) Priz", 'ELEC', C5, 'WALL', 1.10, e_priz_nemli, 'PLUGIN')
E('priz_usb', "USB Şarj Prizi", 'ELEC', C5, 'WALL', 0.40, e_priz_usb, 'PLUGIN')
E('anahtar', "Anahtar (Tekli)", 'ELEC', C5, 'WALL', 1.10, e_anahtar, 'CHECKBOX_HLT')
E('anahtar_cift', "Komütatör (İkili)", 'ELEC', C5, 'WALL', 1.10, e_anahtar_cift, 'CHECKBOX_HLT')
E('vavien', "Vavien Anahtar", 'ELEC', C5, 'WALL', 1.10, e_vavien, 'ARROW_LEFTRIGHT')
E('dimmer', "Dimmer", 'ELEC', C5, 'WALL', 1.10, e_dimmer, 'LIGHT_SUN')
C6 = "Aydınlatma"
E('tavan', "Tavan Armatürü", 'ELEC', C6, 'CEIL', 'TAVAN', e_tavan, 'LIGHT_POINT')
E('avize', "Avize / Sarkıt", 'ELEC', C6, 'CEIL', 'TAVAN', e_avize, 'LIGHT_SPOT')
E('spot', "Gömme Spot", 'ELEC', C6, 'CEIL', 'TAVAN', e_spot, 'LIGHT_SPOT')
E('panel', "Panel LED 60x60", 'ELEC', C6, 'CEIL', 'TAVAN', e_panel, 'LIGHT_AREA')
E('lineer', "Lineer LED 120 cm", 'ELEC', C6, 'CEIL', 'TAVAN', e_lineer, 'LIGHT_AREA')
E('aplik', "Aplik (Duvar Lambası)", 'ELEC', C6, 'WALL', 1.90, e_aplik, 'OUTLINER_OB_LIGHT')
E('acil', "Acil Aydınlatma", 'ELEC', C6, 'WALL', 2.30, e_acil, 'ERROR')
C7 = "Dağıtım & Kutular"
E('pano', "Sigorta Panosu", 'ELEC', C7, 'WALL', 1.60, e_pano, 'MOD_BUILD')
E('elsayac', "Elektrik Sayacı", 'ELEC', C7, 'WALL', 1.70, e_elsayac, 'TIME')
E('buat', "Buat (Yuvarlak)", 'ELEC', C7, 'WALL', 2.50, e_buat, 'MESH_CIRCLE')
E('buat_kare', "Buat (Kare, sıva üstü)", 'ELEC', C7, 'WALL', 2.50, e_buat_kare, 'MESH_PLANE')
E('gomme', "Sıva Altı (Ankastre) Kutu", 'ELEC', C7, 'WALL', 0.40, e_gomme, 'MESH_CYLINDER')
E('topraklama', "Topraklama Çubuğu", 'ELEC', C7, 'FLOOR', 0.0, e_topraklama, 'FORCE_CHARGE')
C8 = "Zayıf Akım & Güvenlik"
E('tv', "TV / Data Prizi", 'ELEC', C8, 'WALL', 0.40, e_tv, 'NETWORK_DRIVE')
E('zil', "Zil Butonu", 'ELEC', C8, 'WALL', 1.40, e_zil, 'SOUND')
E('diafon', "Diafon / İnterkom", 'ELEC', C8, 'WALL', 1.50, e_diafon, 'VIEW_CAMERA')
E('sensor', "Hareket Sensörü", 'ELEC', C8, 'CEIL', 'TAVAN', e_sensor, 'HIDE_OFF')
E('duman', "Duman Dedektörü", 'ELEC', C8, 'CEIL', 'TAVAN', e_duman, 'GHOST_ENABLED')


def elem_height(ed, s):
    h = ed['h']
    if h == 'KOT':
        return s.calisma_kotu
    if h == 'TAVAN':
        return s.tavan_yuksekligi
    return float(h)


def elem_label(eid, s):
    ed = ELEMS[eid]
    lab = ed['label']
    if ed['sized']:
        lab += f" Ø{fmt_mm(s.su_cap)} ({MALZ_LABEL[s.su_malzeme]})"
    return lab


def build_element_mesh(eid, s):
    mb = MB()
    ports = ELEMS[eid]['fn'](mb, s) or []
    return mb_mesh(mb, ELEMS[eid]['label']), ports


def build_element(eid, s):
    ed = ELEMS[eid]
    me, ports = build_element_mesh(eid, s)
    ob = new_object(ed['label'], me, ed['sis'])
    ob["ts_kind"] = "ELEMENT"
    ob["ts_eid"] = eid
    ob["ts_sistem"] = ed['sis']
    ob["ts_label"] = elem_label(eid, s)
    set_ports(ob, ports)
    return ob


# =============================================================================
#  ÇİZİM (GPU / BLF) YARDIMCILARI
# =============================================================================
_SH = {}


def _shader(kind):
    if kind in _SH:
        return _SH[kind]
    names = {'poly': ('POLYLINE_UNIFORM_COLOR', '3D_POLYLINE_UNIFORM_COLOR'),
             'flat': ('UNIFORM_COLOR', '3D_UNIFORM_COLOR')}[kind]
    sh = None
    for n in names:
        try:
            sh = gpu.shader.from_builtin(n)
            break
        except Exception:
            pass
    _SH[kind] = sh
    return sh


def _v3(c):
    return (c[0], c[1], c[2] if len(c) > 2 else 0.0)


def draw_lines(coords, color, width=2.0):
    if len(coords) < 2:
        return
    pts = [_v3(c) for c in coords]
    sh = _shader('poly')
    if sh is not None:
        b = batch_for_shader(sh, 'LINES', {"pos": pts})
        sh.bind()
        vp = gpu.state.viewport_get()
        sh.uniform_float("viewportSize", (vp[2], vp[3]))
        sh.uniform_float("lineWidth", width)
        sh.uniform_float("color", color)
        b.draw(sh)
    else:
        sh = _shader('flat')
        if sh is None:
            return
        gpu.state.line_width_set(width)
        b = batch_for_shader(sh, 'LINES', {"pos": pts})
        sh.bind()
        sh.uniform_float("color", color)
        b.draw(sh)
        gpu.state.line_width_set(1.0)


def draw_rect(x, y, w, h, color):
    sh = _shader('flat')
    if sh is None:
        return
    b = batch_for_shader(sh, 'TRIS', {"pos": [(x, y, 0), (x + w, y, 0), (x + w, y + h, 0),
                                              (x, y + h, 0)]},
                         indices=((0, 1, 2), (0, 2, 3)))
    sh.bind()
    sh.uniform_float("color", color)
    b.draw(sh)


def _ui():
    try:
        return bpy.context.preferences.system.ui_scale
    except Exception:
        return 1.0


def font_size(sz):
    v = max(6, int(sz * _ui()))
    try:
        blf.size(0, v)
    except TypeError:
        blf.size(0, v, 72)


def draw_text_box(x, y, text, size=14, fg=(1, 1, 1, 1), bg=(0.05, 0.05, 0.07, 0.78),
                  center=True):
    font_size(size)
    w, h = blf.dimensions(0, text)
    pad = 5 * _ui()
    if center:
        x -= w / 2
        y -= h / 2
    draw_rect(x - pad, y - pad, w + 2 * pad, h + 2 * pad, bg)
    blf.position(0, x, y, 0)
    blf.color(0, *fg)
    blf.draw(0, text)


def draw_hud(region, area, lines, size=13):
    sc = _ui()
    lh = size * 1.55 * sc
    x = 16 * sc
    for r in area.regions:
        if r.type == 'TOOLS' and r.width > 1:
            x += r.width
    top = region.height - 80 * sc
    font_size(size)
    wmax = max(blf.dimensions(0, t)[0] for t, _ in lines) if lines else 0
    hbox = lh * len(lines) + 12 * sc
    draw_rect(x - 10 * sc, top - hbox + lh * 0.7, wmax + 20 * sc, hbox,
              (0.04, 0.05, 0.08, 0.80))
    draw_rect(x - 10 * sc, top + lh * 0.7 - 3 * sc, wmax + 20 * sc, 3 * sc,
              (0.15, 0.65, 1.0, 1.0))
    y = top
    for t, c in lines:
        font_size(size + (2 if c == ACC else 0))
        blf.position(0, x, y, 0)
        blf.color(0, *c)
        blf.draw(0, t)
        y -= lh


ACC = (0.35, 0.8, 1.0, 1.0)
WHITE = (1, 1, 1, 1)
GRAY = (0.72, 0.74, 0.78, 1)
YEL = (1.0, 0.85, 0.25, 1.0)


def proj(region, rv3d, p):
    return view3d_utils.location_3d_to_region_2d(region, rv3d, p)


def px_per_meter(region, rv3d, p, d):
    a = proj(region, rv3d, p)
    b = proj(region, rv3d, p + d)
    if a is None or b is None:
        return None
    return (b - a).length


def dimension_lines(a, b, region, rv3d):
    """Kılavuz ölçü çizgisi: uzatma çizgileri, ölçü çizgisi, cetvel çentikleri."""
    v = b - a
    L = v.length
    if L < 1e-6:
        return [], None
    d = v / L
    perp = d.cross(ZV)
    perp = XV.copy() if perp.length < 1e-6 else perp.normalized()
    pm = px_per_meter(region, rv3d, a, perp) or 100.0
    pm = max(pm, 1e-6)
    off = 38.0 / pm
    tk = 5.0 / pm
    o = perp * off
    A, B = a + o, b + o
    lines = [a + perp * (off * 0.15), A + perp * tk * 1.5,
             b + perp * (off * 0.15), B + perp * tk * 1.5, A, B]
    pd_ = px_per_meter(region, rv3d, a, d) or 100.0
    step = 10.0
    for c in (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0):
        if c * pd_ >= 7.0:
            step = c
            break
    n = min(int(L / step + 1e-6), 400)
    for k in range(n + 1):
        P = A + d * (k * step)
        ln = tk * (2.2 if k % 10 == 0 else (1.5 if k % 5 == 0 else 0.8))
        lines += [P - perp * ln, P + perp * ln]
    sl = (d + perp).normalized() * tk * 2.2
    lines += [A - sl, A + sl, B - sl, B + sl]
    return lines, (A + B) / 2


def diamonds_2d(region, rv3d, ports, r=5):
    out = []
    for item in ports[:3000]:
        q = proj(region, rv3d, item[0])
        if q is None:
            continue
        x, y = q.x, q.y
        out += [(x - r, y), (x, y + r), (x, y + r), (x + r, y),
                (x + r, y), (x, y - r), (x, y - r), (x - r, y)]
    return out


def find_view3d(context):
    area = context.area
    if area is None or area.type != 'VIEW_3D':
        area = None
        for a in context.window.screen.areas:
            if a.type == 'VIEW_3D':
                area = a
                break
    if area is None:
        return None, None, None
    region = next((r for r in area.regions if r.type == 'WINDOW'), None)
    return area, region, area.spaces.active.region_3d


def mouse_in_view(area, region, event):
    x, y = event.mouse_x, event.mouse_y
    if not (region.x <= x < region.x + region.width and region.y <= y < region.y + region.height):
        return False
    for r in area.regions:
        if r.type in ('UI', 'TOOLS', 'HEADER', 'TOOL_HEADER', 'ASSET_SHELF') and r.width > 1:
            if r.x <= x < r.x + r.width and r.y <= y < r.y + r.height:
                return False
    return True


NAV_EVENTS = {'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE', 'WHEELINMOUSE',
              'WHEELOUTMOUSE', 'TRACKPADPAN', 'TRACKPADZOOM', 'NDOF_MOTION',
              'NDOF_BUTTON_FIT'}


def _cb3d(op):
    try:
        op.draw_3d()
    except ReferenceError:
        pass
    except Exception as ex:
        print("Tesisat Pro çizim hatası:", ex)


def _cb2d(op):
    try:
        op.draw_2d()
    except ReferenceError:
        pass
    except Exception as ex:
        print("Tesisat Pro çizim hatası:", ex)


# =============================================================================
#  OPERATÖR: FARE İLE BORU / HAT ÇİZİMİ
# =============================================================================
class TS_OT_hat_ciz(Operator):
    """Fare ile boru / elektrik hattı çiz. Tık: nokta  •  Rakam: tam uzunluk  •
X/Y/Z: eksen kilidi  •  Sağ tık/Esc: bitir"""
    bl_idname = "tesisat.hat_ciz"
    bl_label = "Hat / Boru Çiz"
    bl_options = {'REGISTER', 'UNDO'}

    sistem: EnumProperty(items=[('SU', "Su", ""), ('ELEC', "Elektrik", "")], default='SU')

    # --------------------------------------------------------------- yaşam döngüsü
    def invoke(self, context, event):
        self.area, self.region, self.rv3d = find_view3d(context)
        if self.region is None:
            self.report({'ERROR'}, "3D Görünüm bulunamadı")
            return {'CANCELLED'}
        self.s = context.scene.tesisat
        self.points, self.segs = [], []
        self.cur, self.cur_dir = None, XV.copy()
        self.typed, self.axis, self.snap = "", None, ""
        self.mouse = (0, 0)
        context.view_layer.update()
        self.ports = gather_ports(set())
        self._h3 = bpy.types.SpaceView3D.draw_handler_add(_cb3d, (self,), 'WINDOW', 'POST_VIEW')
        self._h2 = bpy.types.SpaceView3D.draw_handler_add(_cb2d, (self,), 'WINDOW', 'POST_PIXEL')
        context.window_manager.modal_handler_add(self)
        try:
            context.workspace.status_text_set(
                "Sol tık/Enter: nokta | Rakam: uzunluk | X/Y/Z: eksen | Shift: açı | "
                "Ctrl: ızgara | Geri Sil: geri al | S/A/E: ızgara/açı/dirsek | Sağ tık/Esc: bitir")
        except Exception:
            pass
        if mouse_in_view(self.area, self.region, event):
            self.mouse_update(event)
        return {'RUNNING_MODAL'}

    def cleanup(self, context):
        for h in ("_h3", "_h2"):
            hh = getattr(self, h, None)
            if hh is not None:
                bpy.types.SpaceView3D.draw_handler_remove(hh, 'WINDOW')
                setattr(self, h, None)
        try:
            context.workspace.status_text_set(None)
        except Exception:
            pass
        if self.area:
            self.area.tag_redraw()

    def finish(self, context):
        self.cleanup(context)
        if not self.segs:
            return {'CANCELLED'}
        total = sum((sg['b'] - sg['a']).length for sg in self.segs)
        self.report({'INFO'}, f"{len(self.segs)} parça çizildi, toplam {total:.3f} m")
        return {'FINISHED'}

    def modal(self, context, event):
        try:
            return self._modal(context, event)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            self.cleanup(context)
            self.report({'ERROR'}, f"Tesisat Pro hata: {ex}")
            return {'CANCELLED'}

    def _modal(self, context, event):
        self.area.tag_redraw()
        et, ev = event.type, event.value
        if et in NAV_EVENTS:
            return {'PASS_THROUGH'}
        inside = mouse_in_view(self.area, self.region, event)
        if et == 'MOUSEMOVE':
            if inside:
                self.mouse_update(event)
            return {'PASS_THROUGH'}
        if not inside and et != 'ESC':
            return {'PASS_THROUGH'}
        if et in {'LEFT_SHIFT', 'RIGHT_SHIFT', 'LEFT_CTRL', 'RIGHT_CTRL'}:
            self.mouse_update(event)
            return {'RUNNING_MODAL'}
        if ev != 'PRESS':
            return {'RUNNING_MODAL'}

        s = self.s
        if et in {'ESC', 'RIGHTMOUSE'}:
            return self.finish(context)
        if et in {'LEFTMOUSE', 'RET', 'NUMPAD_ENTER', 'SPACE'}:
            self.confirm(context)
            self.mouse_update(event)
            return {'RUNNING_MODAL'}
        if et == 'BACK_SPACE':
            if self.typed:
                self.typed = self.typed[:-1]
            else:
                self.undo_last(context)
            self.mouse_update(event)
            return {'RUNNING_MODAL'}
        if et in {'X', 'Y', 'Z'}:
            self.axis = None if self.axis == et else et
            self.mouse_update(event)
            return {'RUNNING_MODAL'}
        if et == 'S':
            s.grid_snap = not s.grid_snap
        elif et == 'A':
            s.aci_snap = not s.aci_snap
        elif et == 'E':
            s.otomatik_dirsek = not s.otomatik_dirsek
        elif et in {'PAGE_UP', 'PAGE_DOWN'} and not self.points:
            stp = s.grid_adim if s.grid_adim > 0 else 0.05
            s.calisma_kotu += stp if et == 'PAGE_UP' else -stp
        else:
            uc = event.unicode
            numkeys = {'ZERO': '0', 'ONE': '1', 'TWO': '2', 'THREE': '3', 'FOUR': '4',
                       'FIVE': '5', 'SIX': '6', 'SEVEN': '7', 'EIGHT': '8', 'NINE': '9',
                       'NUMPAD_0': '0'}
            if uc and uc in "0123456789":
                self.typed += uc
            elif et in numkeys:
                self.typed += numkeys[et]
            elif uc in (".", ",") or et in {'PERIOD', 'NUMPAD_PERIOD', 'COMMA'}:
                if "." not in self.typed:
                    self.typed += "."
            elif uc == "-" or et in {'MINUS', 'NUMPAD_MINUS'}:
                self.typed = self.typed[1:] if self.typed.startswith("-") else "-" + self.typed
        self.mouse_update(event)
        return {'RUNNING_MODAL'}

    # ------------------------------------------------------------------ hesap
    def mouse_update(self, event):
        mx = event.mouse_x - self.region.x
        my = event.mouse_y - self.region.y
        self.mouse = (mx, my)
        p, info = self.compute_point(mx, my, event.shift, event.ctrl)
        if p is not None:
            self.cur, self.snap = p, info

    def vertical_z(self, o, d, last, my):
        vd = self.rv3d.view_rotation @ Vector((0, 0, -1))
        n = Vector((vd.x, vd.y, 0.0))
        if n.length > 0.05:
            hit = geometry.intersect_line_plane(o, o + d, last, n.normalized())
            if hit is not None:
                return hit.z
        p0 = proj(self.region, self.rv3d, last)
        pm = px_per_meter(self.region, self.rv3d, last, XV)
        if p0 is not None and pm:
            return last.z + (my - p0.y) / pm
        return last.z

    def compute_point(self, mx, my, shift, ctrl):
        s, reg, rv = self.s, self.region, self.rv3d
        o = view3d_utils.region_2d_to_origin_3d(reg, rv, (mx, my))
        d = view3d_utils.region_2d_to_vector_3d(reg, rv, (mx, my))
        last = self.points[-1] if self.points else None
        grid = (s.grid_snap != ctrl) and s.grid_adim > 0
        stp = s.grid_adim

        if s.port_snap and self.axis is None and not self.typed:
            hit = nearest_port(self.ports, reg, rv, mx, my, s.port_px)
            if hit is not None:
                return hit[0].copy(), "PORT"

        if last is None:
            p = geometry.intersect_line_plane(o, o + d, Vector((0, 0, s.calisma_kotu)), ZV)
            if p is None:
                return None, ""
            if grid:
                p.x = round(p.x / stp) * stp
                p.y = round(p.y / stp) * stp
            return p, ("IZGARA" if grid else "")

        info = ""
        if self.axis == 'Z':
            z = self.vertical_z(o, d, last, my)
            dz = z - last.z
            direction = Vector((0, 0, 1.0 if dz >= 0 else -1.0))
            L = abs(dz)
        else:
            p = geometry.intersect_line_plane(o, o + d, last, ZV)
            if p is None:
                return self.cur, self.snap
            v = p - last
            v.z = 0.0
            if self.axis == 'X':
                direction = Vector((1.0 if v.x >= 0 else -1.0, 0, 0))
                L = abs(v.x)
            elif self.axis == 'Y':
                direction = Vector((0, 1.0 if v.y >= 0 else -1.0, 0))
                L = abs(v.y)
            else:
                L = v.length
                if L < 1e-9:
                    direction = self.cur_dir.copy()
                else:
                    ang = math.atan2(v.y, v.x)
                    if s.aci_snap != shift and s.aci_adim > 0:
                        st = math.radians(s.aci_adim)
                        ang = round(ang / st) * st
                        info = "AÇI"
                    direction = Vector((math.cos(ang), math.sin(ang), 0))
        if grid:
            L = round(L / stp) * stp
            info = (info + " + " if info else "") + "IZGARA"
        if self.typed:
            try:
                L = float(self.typed.replace(",", "."))
                info = "SAYISAL GİRİŞ"
            except ValueError:
                pass
        self.cur_dir = direction
        return last + direction * L, info

    # ----------------------------------------------------------- segment işlemleri
    def confirm(self, context):
        if self.cur is None:
            return
        if not self.points:
            self.points.append(self.cur.copy())
            self.typed = ""
            return
        last = self.points[-1]
        if (self.cur - last).length < 1e-4:
            return
        self.add_segment(context, last.copy(), self.cur.copy())
        self.points.append(self.cur.copy())
        self.typed = ""
        context.view_layer.update()
        self.ports = gather_ports(set())

    def build_seg(self, sg):
        a, b, pd = sg['a'], sg['b'], sg['pd']
        d = (b - a).normalized()
        pa = a + d * sg['ta']
        pb = b - d * sg['tb']
        name = "Boru" if self.sistem == 'SU' else ("Kablo" if pd['cable'] else "Hat")
        sg['obj'] = create_path_obj(name, [pa, pb], pd, self.sistem, 'PIPE', self.s.segment,
                                    nominal_len=(b - a).length,
                                    port_a=sg['ta'] <= 0, port_b=sg['tb'] <= 0)

    def rebuild_seg(self, sg):
        remove_object(sg.get('obj'))
        self.build_seg(sg)

    def add_segment(self, context, a, b):
        s = self.s
        pd = current_profile(s, self.sistem)
        sg = dict(a=a, b=b, pd=pd, obj=None, elbow=None, ta=0.0, tb=0.0)
        prev = self.segs[-1] if self.segs else None
        if prev is not None and s.otomatik_dirsek and (prev['b'] - a).length < 1e-6:
            d1 = (prev['b'] - prev['a']).normalized()
            d2 = (b - a).normalized()
            th = d1.angle(d2) if d1.length > 0 and d2.length > 0 else 0.0
            if math.radians(1.0) < th < math.radians(178.0):
                rb = max(s.dirsek_carpan, 0.5) * pd['size']
                avail = min((prev['b'] - prev['a']).length - prev['ta'], (b - a).length) * 0.9
                if rb * math.tan(th / 2) > avail:
                    rb = avail / math.tan(th / 2)
                arc = corner_arc(a, d1, d2, rb, max(4, int(math.degrees(th) / 7.5)))
                if arc is not None and rb > 1e-5:
                    pts, T = arc
                    prev['tb'] = T
                    sg['ta'] = T
                    self.rebuild_seg(prev)
                    fit = (self.sistem == 'SU')
                    if self.sistem == 'SU':
                        nm = "Dirsek"
                    elif pd['cable']:
                        nm = "Büküm"
                    else:
                        nm = "Köşe"
                    el = create_path_obj(nm, pts, pd, self.sistem, 'ELBOW', s.segment, fit=fit)
                    deg = math.degrees(th)
                    el["ts_aci"] = round(deg, 1)
                    el["ts_label"] = f"{nm} {deg:.0f}° - {pd['label']}"
                    sg['elbow'] = el
        self.build_seg(sg)
        self.segs.append(sg)

    def undo_last(self, context):
        if self.segs:
            sg = self.segs.pop()
            remove_object(sg.get('obj'))
            remove_object(sg.get('elbow'))
            if self.points:
                self.points.pop()
            if self.segs:
                prev = self.segs[-1]
                if prev['tb'] > 0:
                    prev['tb'] = 0.0
                    self.rebuild_seg(prev)
            context.view_layer.update()
            self.ports = gather_ports(set())
        elif self.points:
            self.points.pop()

    # ------------------------------------------------------------------ çizim
    def draw_3d(self):
        ctx = bpy.context
        region, rv = ctx.region, ctx.region_data
        if rv is None:
            return
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_test_set('NONE')
        if len(self.points) > 1:
            ln = []
            for i in range(len(self.points) - 1):
                ln += [self.points[i], self.points[i + 1]]
            draw_lines(ln, (1, 1, 1, 0.35), 1.5)
        if self.points and self.cur is not None:
            a, b = self.points[-1], self.cur
            if self.axis:
                axv = {'X': XV, 'Y': YV, 'Z': ZV}[self.axis]
                axc = {'X': (1, 0.25, 0.25, 0.7), 'Y': (0.4, 1, 0.3, 0.7),
                       'Z': (0.3, 0.55, 1, 0.7)}[self.axis]
                draw_lines([a - axv * 1000, a + axv * 1000], axc, 1.0)
            col = mat_spec(current_profile(self.s, self.sistem)['mat'])[0]
            draw_lines([a, b], (col[0], col[1], col[2], 1.0), 5.0)
            dl, _ = dimension_lines(a, b, region, rv)
            draw_lines(dl, (1.0, 0.85, 0.25, 0.95), 1.4)
        gpu.state.blend_set('NONE')

    def draw_2d(self):
        ctx = bpy.context
        region, rv = ctx.region, ctx.region_data
        if rv is None:
            return
        s = self.s
        gpu.state.blend_set('ALPHA')
        if s.port_goster and self.ports:
            draw_lines(diamonds_2d(region, rv, self.ports), (0.2, 1.0, 0.6, 0.85), 1.5)
        if self.cur is not None:
            q = proj(region, rv, self.cur)
            if q is not None:
                c = YEL if self.snap == "PORT" else ((0.3, 0.9, 1, 1) if self.snap else WHITE)
                r = 9 if self.snap == "PORT" else 7
                draw_lines([(q.x - r, q.y), (q.x + r, q.y), (q.x, q.y - r), (q.x, q.y + r)], c, 2)
                if self.snap == "PORT":
                    draw_lines(diamonds_2d(region, rv, [(self.cur,)], 11), YEL, 2)
        is_main = region.as_pointer() == self.region.as_pointer()
        L = 0.0
        if self.points and self.cur is not None:
            a, b = self.points[-1], self.cur
            L = (b - a).length
            _, mid = dimension_lines(a, b, region, rv)
            if mid is not None:
                q = proj(region, rv, mid)
                if q is not None:
                    txt = f"{L:.3f} m"
                    if self.typed:
                        txt = f"[ {self.typed} ]   {txt}"
                    draw_text_box(q.x, q.y, txt, 15, WHITE, (0.1, 0.35, 0.75, 0.88))
                    v = b - a
                    if abs(v.z) > 1e-6 and math.hypot(v.x, v.y) < 1e-6:
                        at = "Dikey " + ("yukarı" if v.z > 0 else "aşağı")
                    else:
                        at = f"Açı {math.degrees(math.atan2(v.y, v.x)) % 360:.1f}°"
                    draw_text_box(q.x, q.y - 24 * _ui(), at, 11, GRAY, (0, 0, 0, 0.6))
            if is_main:
                mx, my = self.mouse
                draw_text_box(mx + 22, my - 22, f"{L:.3f} m", 12, YEL, (0, 0, 0, 0.65),
                              center=False)
        if is_main:
            pd = current_profile(s, self.sistem)
            total = sum((sg['b'] - sg['a']).length for sg in self.segs)
            z = self.points[-1].z if self.points else s.calisma_kotu
            if self.sistem == 'SU':
                title = "SU TESİSATI  ·  BORU ÇİZİMİ"
                olcu = f"Dış çap Ø {s.su_cap:.4f} m   |   Et kalınlığı {s.su_et:.4f} m"
            else:
                title = "ELEKTRİK TESİSATI  ·  HAT ÇİZİMİ"
                olcu = f"Kesit boyutu: {pd['size']*1000:.1f} mm"
            ac = lambda b: "Açık" if b else "Kapalı"
            lines = [
                (title, ACC),
                (pd['label'], WHITE),
                (olcu, WHITE),
                (f"Bu parça: {L:.3f} m    Toplam: {total:.3f} m    Parça sayısı: {len(self.segs)}", YEL),
                (f"Kot (Z): {z:.3f} m   |   Eksen kilidi: {self.axis or 'Yok'}   |   "
                 f"Yakalama: {self.snap or '-'}", WHITE),
                (f"[S] Izgara: {ac(s.grid_snap)} ({s.grid_adim:.3f} m)   [A] Açı: {ac(s.aci_snap)} "
                 f"({s.aci_adim:.0f}°)   [E] Oto. dirsek: {ac(s.otomatik_dirsek)}", GRAY),
                ("Sol tık / Enter: nokta  ·  Rakam yaz: tam uzunluk (ör. 2 → 2 m)  ·  "
                 "X / Y / Z: eksen kilidi (Z = dikey)", GRAY),
                ("Shift: açı yakalama  ·  Ctrl: ızgara aç/kapa  ·  Geri Sil: son parçayı geri al  ·  "
                 "PgUp/PgDn: başlangıç kotu  ·  Sağ tık/Esc: bitir", GRAY),
            ]
            draw_hud(region, self.area, lines)
        gpu.state.blend_set('NONE')


# =============================================================================
#  OPERATÖR: ELEMAN YERLEŞTİRME
# =============================================================================
class TS_OT_yerlestir(Operator):
    """Elemanı fare ile yerleştir. Duvara/tavana/zemine veya boru ucuna otomatik yapışır"""
    bl_idname = "tesisat.yerlestir"
    bl_label = "Eleman Yerleştir"
    bl_options = {'REGISTER', 'UNDO'}

    eleman: StringProperty(default="priz")

    @classmethod
    def description(cls, context, props):
        ed = ELEMS.get(props.eleman)
        if ed is None:
            return "Eleman yerleştir"
        return f"{ed['label']} yerleştir (fare ile). R: döndür, Sağ tık: bitir"

    def invoke(self, context, event):
        if self.eleman not in ELEMS:
            self.report({'ERROR'}, "Bilinmeyen eleman")
            return {'CANCELLED'}
        self.area, self.region, self.rv3d = find_view3d(context)
        if self.region is None:
            self.report({'ERROR'}, "3D Görünüm bulunamadı")
            return {'CANCELLED'}
        self.s = context.scene.tesisat
        self.rot, self.zoff, self.count = 0.0, 0.0, 0
        self.mode = "-"
        self.mouse = (0, 0)
        self.preview = build_element(self.eleman, self.s)
        context.view_layer.update()
        self.ports = gather_ports({self.preview})
        self._h3 = bpy.types.SpaceView3D.draw_handler_add(_cb3d, (self,), 'WINDOW', 'POST_VIEW')
        self._h2 = bpy.types.SpaceView3D.draw_handler_add(_cb2d, (self,), 'WINDOW', 'POST_PIXEL')
        context.window_manager.modal_handler_add(self)
        try:
            context.workspace.status_text_set(
                "Sol tık: yerleştir | R/Shift+R: 90° | Q/E: 15° | PgUp/PgDn: yükseklik | "
                "H: sabit yükseklik | T: yüzeye yapış | Sağ tık/Esc: bitir")
        except Exception:
            pass
        if mouse_in_view(self.area, self.region, event):
            self.update(context, event)
        return {'RUNNING_MODAL'}

    def cleanup(self, context):
        for h in ("_h3", "_h2"):
            hh = getattr(self, h, None)
            if hh is not None:
                bpy.types.SpaceView3D.draw_handler_remove(hh, 'WINDOW')
                setattr(self, h, None)
        try:
            context.workspace.status_text_set(None)
        except Exception:
            pass
        if self.area:
            self.area.tag_redraw()

    def modal(self, context, event):
        try:
            return self._modal(context, event)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            remove_object(getattr(self, "preview", None))
            self.cleanup(context)
            self.report({'ERROR'}, f"Tesisat Pro hata: {ex}")
            return {'CANCELLED'}

    def _modal(self, context, event):
        self.area.tag_redraw()
        et, ev = event.type, event.value
        if et in NAV_EVENTS:
            return {'PASS_THROUGH'}
        inside = mouse_in_view(self.area, self.region, event)
        if et == 'MOUSEMOVE':
            if inside:
                self.update(context, event)
            return {'PASS_THROUGH'}
        if not inside and et != 'ESC':
            return {'PASS_THROUGH'}
        if et in {'LEFT_CTRL', 'RIGHT_CTRL'}:
            self.update(context, event)
            return {'RUNNING_MODAL'}
        if ev != 'PRESS':
            return {'RUNNING_MODAL'}
        s = self.s
        if et in {'ESC', 'RIGHTMOUSE'}:
            remove_object(self.preview)
            self.preview = None
            self.cleanup(context)
            if self.count:
                self.report({'INFO'}, f"{self.count} adet {ELEMS[self.eleman]['label']} yerleştirildi")
                return {'FINISHED'}
            return {'CANCELLED'}
        if et in {'LEFTMOUSE', 'RET', 'NUMPAD_ENTER', 'SPACE'}:
            placed = self.preview
            placed.select_set(True)
            self.count += 1
            self.preview = build_element(self.eleman, s)
            context.view_layer.update()
            self.ports = gather_ports({self.preview})
        elif et == 'R':
            self.rot += math.radians(-90 if event.shift else 90)
        elif et == 'Q':
            self.rot -= math.radians(15)
        elif et == 'E':
            self.rot += math.radians(15)
        elif et in {'PAGE_UP', 'UP_ARROW'}:
            self.zoff += 0.05
        elif et in {'PAGE_DOWN', 'DOWN_ARROW'}:
            self.zoff -= 0.05
        elif et == 'H':
            s.yukseklik_sabit = not s.yukseklik_sabit
        elif et == 'T':
            s.yuzeye_yapis = not s.yuzeye_yapis
        self.update(context, event)
        return {'RUNNING_MODAL'}

    def update(self, context, event):
        ob = self.preview
        if ob is None:
            return
        s = self.s
        ed = ELEMS[self.eleman]
        mx = event.mouse_x - self.region.x
        my = event.mouse_y - self.region.y
        self.mouse = (mx, my)
        o = view3d_utils.region_2d_to_origin_3d(self.region, self.rv3d, (mx, my))
        d = view3d_utils.region_2d_to_vector_3d(self.region, self.rv3d, (mx, my))
        base_h = elem_height(ed, s)
        q = Quaternion(ZV, self.rot)
        loc, mode = None, "Düzlem"
        lp = read_ports_local(ob)
        if s.port_snap and lp:
            hit = nearest_port(self.ports, self.region, self.rv3d, mx, my, s.port_px)
            if hit is not None:
                P, dw, _ = hit
                pp, pdl = lp[0]
                q = Quaternion(dw, self.rot) @ pdl.rotation_difference(-dw)
                loc = P - (q @ pp)
                mode = "Port (boru ucu)"
        if loc is None and s.yuzeye_yapis and ed['mount'] != 'FREE':
            h = raycast_scene(context, o, d, {ob})
            if h is not None:
                P, N = h
                m = ed['mount']
                if m == 'WALL' and abs(N.z) < 0.5:
                    q = Quaternion(ZV, math.atan2(N.x, -N.y))
                    loc = P + N * 0.0005
                    if s.yukseklik_sabit:
                        loc.z = base_h
                    mode = "Duvar"
                elif m == 'CEIL' and N.z < -0.5:
                    loc, mode = P.copy(), "Tavan yüzeyi"
                elif m == 'FLOOR' and N.z > 0.5:
                    loc, mode = P.copy(), "Zemin / yüzey"
        if loc is None:
            p = geometry.intersect_line_plane(o, o + d, Vector((0, 0, base_h)), ZV)
            if p is None:
                return
            if (s.grid_snap != event.ctrl) and s.grid_adim > 0:
                st = s.grid_adim
                p.x = round(p.x / st) * st
                p.y = round(p.y / st) * st
            loc = p
        if not mode.startswith("Port"):
            loc.z += self.zoff
        self.mode = mode
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = q
        ob.location = loc

    def draw_3d(self):
        pass

    def draw_2d(self):
        ctx = bpy.context
        region, rv = ctx.region, ctx.region_data
        if rv is None or self.preview is None:
            return
        s = self.s
        gpu.state.blend_set('ALPHA')
        if s.port_goster and self.ports and read_ports_local(self.preview):
            draw_lines(diamonds_2d(region, rv, self.ports), (0.2, 1.0, 0.6, 0.85), 1.5)
        loc = self.preview.location
        q = proj(region, rv, loc)
        if q is not None:
            draw_text_box(q.x, q.y + 30 * _ui(), f"Z = {loc.z:.2f} m", 12, YEL, (0, 0, 0, 0.65))
        if region.as_pointer() == self.region.as_pointer():
            ed = ELEMS[self.eleman]
            ac = lambda b: "Açık" if b else "Kapalı"
            lines = [
                (("SU TESİSATI" if ed['sis'] == 'SU' else "ELEKTRİK TESİSATI") +
                 "  ·  ELEMAN YERLEŞTİR", ACC),
                (elem_label(self.eleman, s), WHITE),
                (f"Konum: X {loc.x:.3f}  Y {loc.y:.3f}  Z {loc.z:.3f} m   |   "
                 f"Dönüş: {math.degrees(self.rot) % 360:.0f}°   |   Yerleşen: {self.count}", YEL),
                (f"Yakalama: {self.mode}   |   Varsayılan montaj yüksekliği: "
                 f"{elem_height(ed, s):.2f} m (ofset {self.zoff:+.2f})", WHITE),
                (f"[T] Yüzeye yapış: {ac(s.yuzeye_yapis)}   [H] Sabit yükseklik: "
                 f"{ac(s.yukseklik_sabit)}   [Ctrl] Izgara", GRAY),
                ("Sol tık: yerleştir (devam eder)  ·  R / Shift+R: 90°  ·  Q / E: 15°  ·  "
                 "PgUp / PgDn: yükseklik  ·  Sağ tık / Esc: bitir", GRAY),
            ]
            draw_hud(region, self.area, lines)
        gpu.state.blend_set('NONE')


# =============================================================================
#  ARAÇLAR: GÜNCELLE, METRAJ, CSV, GÖRÜNÜRLÜK, KILAVUZ
# =============================================================================
class TS_OT_guncelle(Operator):
    """Seçili boru/hat/elemanları paneldeki güncel ölçü ve malzemeye göre yeniden oluştur"""
    bl_idname = "tesisat.guncelle"
    bl_label = "Seçilileri Güncelle"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        s = context.scene.tesisat
        n = 0
        for ob in context.selected_objects:
            k = ob.get("ts_kind")
            if k in ('PIPE', 'ELBOW'):
                sis = ob.get("ts_sistem", 'SU')
                pd = current_profile(s, sis)
                a = list(ob["ts_path"])
                pts = [Vector(a[i:i + 3]) for i in range(0, len(a) - 2, 3)]
                swap_mesh(ob, path_mesh(ob.name, pts, pd, s.segment, bool(ob.get("ts_fit", False))))
                ob["ts_cable"] = bool(pd['cable'])
                if k == 'PIPE':
                    ob["ts_label"] = pd['label']
                else:
                    nm = "Dirsek" if sis == 'SU' else ("Büküm" if pd['cable'] else "Köşe")
                    ob["ts_label"] = f"{nm} {ob.get('ts_aci', 90):.0f}° - {pd['label']}"
                n += 1
            elif k == 'ELEMENT' and ob.get("ts_eid") in ELEMS:
                eid = ob["ts_eid"]
                me, ports = build_element_mesh(eid, s)
                swap_mesh(ob, me)
                set_ports(ob, ports)
                ob["ts_label"] = elem_label(eid, s)
                n += 1
        self.report({'INFO'}, f"{n} nesne güncellendi")
        return {'FINISHED'}


def compute_metraj(scene):
    pipes, parts = {}, {}
    for ob in scene.objects:
        k = ob.get("ts_kind")
        if not k:
            continue
        sis = "Su" if ob.get("ts_sistem") == 'SU' else "Elektrik"
        lab = ob.get("ts_label", ob.name)
        if k == 'PIPE':
            pipes[(sis, lab)] = pipes.get((sis, lab), 0.0) + float(ob.get("ts_len", 0.0))
        elif k == 'ELBOW':
            if ob.get("ts_cable"):
                continue
            parts[(sis, lab)] = parts.get((sis, lab), 0) + 1
        elif k == 'ELEMENT':
            parts[(sis, lab)] = parts.get((sis, lab), 0) + 1
    rows = []
    for (sis, lab), L in sorted(pipes.items()):
        rows.append((sis, "Boru / Hat", lab, L, "m"))
    for (sis, lab), c in sorted(parts.items()):
        rows.append((sis, "Parça / Eleman", lab, c, "adet"))
    return rows


_METRAJ = []


class TS_OT_metraj(Operator):
    """Sahnedeki tüm tesisatın metrajını (malzeme listesi) çıkar"""
    bl_idname = "tesisat.metraj"
    bl_label = "Metraj (Malzeme Listesi)"

    def invoke(self, context, event):
        _METRAJ[:] = compute_metraj(context.scene)
        return context.window_manager.invoke_props_dialog(self, width=560)

    def draw(self, context):
        col = self.layout.column(align=True)
        if not _METRAJ:
            col.label(text="Sahnede Tesisat Pro nesnesi bulunamadı.", icon='INFO')
            return
        cur = None
        for sis, tur, lab, q, u in _METRAJ:
            if (sis, tur) != cur:
                cur = (sis, tur)
                col.separator()
                safe_label(col, f"{sis.upper()} — {tur}",
                           'MOD_FLUIDSIM' if sis == "Su" else 'FORCE_CHARGE')
            r = col.row()
            r.label(text="   " + lab)
            r.label(text=(f"{q:.2f} m" if u == "m" else f"{q} adet"))
        col.separator()
        col.label(text="Tamam'a basınca liste 'Tesisat_Metraj' metin belgesine yazılır.", icon='TEXT')

    def execute(self, context):
        rows = _METRAJ or compute_metraj(context.scene)
        t = bpy.data.texts.get("Tesisat_Metraj") or bpy.data.texts.new("Tesisat_Metraj")
        t.clear()
        t.write("TESİSAT PRO - METRAJ LİSTESİ\n")
        t.write(f"Hazırlayan eklenti: Tesisat Pro ({YAPIMCI})\n")
        t.write("=" * 64 + "\n")
        for sis, tur, lab, q, u in rows:
            qq = f"{q:.2f} m" if u == "m" else f"{q} adet"
            t.write(f"{sis:<9} | {tur:<15} | {lab:<48} | {qq}\n")
        self.report({'INFO'}, "Metraj 'Tesisat_Metraj' metin belgesine yazıldı")
        return {'FINISHED'}


class TS_OT_csv(Operator, ExportHelper):
    """Metrajı Excel'de açılabilen CSV dosyasına aktar"""
    bl_idname = "tesisat.csv_disa"
    bl_label = "Metraj CSV Dışa Aktar"
    filename_ext = ".csv"
    filter_glob: StringProperty(default="*.csv", options={'HIDDEN'})

    def execute(self, context):
        rows = compute_metraj(context.scene)
        try:
            with open(self.filepath, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Sistem", "Tür", "Malzeme / Eleman", "Miktar", "Birim"])
                for sis, tur, lab, q, u in rows:
                    w.writerow([sis, tur, lab,
                                (f"{q:.2f}".replace(".", ",") if u == "m" else q), u])
        except OSError as ex:
            self.report({'ERROR'}, f"Dosya yazılamadı: {ex}")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Metraj kaydedildi: {self.filepath}")
        return {'FINISHED'}


def _find_lc(lc, name):
    if lc.collection.name == name:
        return lc
    for ch in lc.children:
        r = _find_lc(ch, name)
        if r:
            return r
    return None


class TS_OT_gorunurluk(Operator):
    """Su veya elektrik tesisatını göster / gizle"""
    bl_idname = "tesisat.gorunurluk"
    bl_label = "Göster / Gizle"

    sistem: EnumProperty(items=[('SU', "Su", ""), ('ELEC', "Elektrik", "")])

    def execute(self, context):
        lc = _find_lc(context.view_layer.layer_collection, COLL_NAMES[self.sistem])
        if lc is None:
            self.report({'WARNING'}, "Bu sisteme ait koleksiyon henüz yok")
            return {'CANCELLED'}
        lc.hide_viewport = not lc.hide_viewport
        return {'FINISHED'}


KILAVUZ = [
    "BORU / HAT ÇİZİMİ",
    "  1) Panelden çap, et kalınlığı, malzeme ve hat tipini seç.",
    "  2) 'BORU ÇİZ' / 'HAT ÇİZ' düğmesine bas, 3D görünümde başlangıç noktasına tıkla.",
    "  3) Fareyi hareket ettir: sarı kılavuz ölçü çizgisi ve uzunluk canlı görünür.",
    "  4) Tam ölçü için rakam yaz (ör. 2 → 2 m, 0,75 → 75 cm) ve Enter'a bas.",
    "  5) X / Y / Z ile eksen kilitle (Z = dikey kolon). Shift: açı, Ctrl: ızgara.",
    "  6) Geri Sil son parçayı geri alır, Sağ tık / Esc çizimi bitirir.",
    "  Köşelerde dirsek otomatik oluşur; yeşil elmaslar boru uçlarıdır (yapışma noktası).",
    "",
    "ELEMAN YERLEŞTİRME",
    "  Düğmeye bas → eleman fareyi takip eder → sol tık ile yerleştir (devam eder).",
    "  Duvar elemanları duvara dik döner, tavan elemanları tavana yapışır.",
    "  Bağlantı parçaları boru ucuna yaklaşınca otomatik hizalanır.",
    "  R: 90° döndür, Q/E: 15°, PgUp/PgDn: yükseklik, Sağ tık: bitir.",
    "",
    "Örnek: Çap 0,5 - Et 0,02 - 2 m boru → Özel ölçü seç, Çap=0.5, Et=0.02 gir,",
    "  BORU ÇİZ, başlangıca tıkla, 2 yaz, Enter, Esc.",
]


class TS_OT_kilavuz(Operator):
    """Kullanım kılavuzunu göster"""
    bl_idname = "tesisat.kilavuz"
    bl_label = "Kılavuz"

    def execute(self, context):
        def draw(self_, ctx):
            for ln in KILAVUZ:
                self_.layout.label(text=ln)
        context.window_manager.popup_menu(draw, title="Tesisat Pro - Kılavuz", icon='QUESTION')
        return {'FINISHED'}


# =============================================================================
#  AYARLAR
# =============================================================================
def _upd_su_olcu(self, context):
    for eid, lab, malz, dmm, tmm in SU_OLCULER:
        if eid == self.su_olcu and malz:
            self.su_malzeme = malz
            self.su_cap = dmm / 1000.0
            self.su_et = tmm / 1000.0
            if malz == 'PVC' and self.su_hat in ('SOGUK', 'SICAK'):
                self.su_hat = 'PIS'
            break


class TS_Ayarlar(PropertyGroup):
    # --- su
    su_hat: EnumProperty(name="Hat", items=[(k, l, "") for k, l, _ in SU_HATLARI], default='SOGUK')
    su_malzeme: EnumProperty(name="Malzeme", items=[(k, l, "") for k, l in SU_MALZEME], default='PPR')
    su_olcu: EnumProperty(name="Hazır Ölçü", items=[(i[0], i[1], "") for i in SU_OLCULER],
                          default='PPR_25', update=_upd_su_olcu)
    su_cap: FloatProperty(name="Dış Çap", default=0.025, min=0.002, max=5.0, precision=4,
                          step=0.1, subtype='DISTANCE', unit='LENGTH')
    su_et: FloatProperty(name="Et Kalınlığı", default=0.0042, min=0.0, max=1.0, precision=4,
                         step=0.01, subtype='DISTANCE', unit='LENGTH')
    kollektor_cikis: IntProperty(name="Kollektör Çıkış", default=4, min=2, max=16)
    radyator_boy: FloatProperty(name="Radyatör Boyu", default=1.0, min=0.3, max=3.0,
                                subtype='DISTANCE', unit='LENGTH')
    radyator_yukseklik: FloatProperty(name="Radyatör Yüksekliği", default=0.6, min=0.2, max=1.2,
                                      subtype='DISTANCE', unit='LENGTH')
    # --- elektrik
    el_hat: EnumProperty(name="Hat Tipi", items=ELEC_HATLAR, default='SPIRAL')
    el_boru_olcu: EnumProperty(name="Boru Çapı", items=EL_BORU, default='20')
    el_nym: EnumProperty(name="NYM Kesit", items=EL_NYM, default='3x2.5')
    el_nya: EnumProperty(name="NYA Kesit", items=EL_NYA, default='2.5')
    el_kanal: EnumProperty(name="Kanal Ölçüsü", items=EL_KANAL, default='40x25')
    el_tava: EnumProperty(name="Tava Ölçüsü", items=EL_TAVA, default='200x60')
    pano_modul: IntProperty(name="Pano Modül Sayısı", default=12, min=4, max=48)
    # --- çizim
    calisma_kotu: FloatProperty(name="Çalışma Kotu (Z)", default=0.0, precision=3,
                                subtype='DISTANCE', unit='LENGTH',
                                description="Çizimin başladığı yükseklik")
    tavan_yuksekligi: FloatProperty(name="Tavan Yüksekliği", default=2.80, min=1.5, max=20,
                                    subtype='DISTANCE', unit='LENGTH')
    grid_snap: BoolProperty(name="Izgara / Uzunluk Yakalama", default=True)
    grid_adim: FloatProperty(name="Adım", default=0.05, min=0.0, max=10, precision=3,
                             subtype='DISTANCE', unit='LENGTH')
    aci_snap: BoolProperty(name="Açı Yakalama", default=True)
    aci_adim: FloatProperty(name="Açı Adımı (°)", default=15.0, min=1.0, max=90.0)
    port_snap: BoolProperty(name="Boru Ucuna Yapış", default=True)
    port_px: IntProperty(name="Yapışma Mesafesi (px)", default=14, min=4, max=60)
    port_goster: BoolProperty(name="Bağlantı Noktalarını Göster", default=True)
    otomatik_dirsek: BoolProperty(name="Otomatik Dirsek", default=True)
    dirsek_carpan: FloatProperty(name="Dirsek Yarıçapı (x Çap)", default=1.5, min=0.5, max=10)
    segment: IntProperty(name="Yuvarlaklık (Segment)", default=24, min=6, max=64)
    yuzeye_yapis: BoolProperty(name="Yüzeye Yapış (duvar/tavan)", default=True)
    yukseklik_sabit: BoolProperty(name="Montaj Yüksekliğini Sabitle", default=True)


# =============================================================================
#  PANELLER
# =============================================================================
def safe_op(layout, idname, text, icon='NONE'):
    try:
        return layout.operator(idname, text=text, icon=icon)
    except TypeError:
        return layout.operator(idname, text=text)


def safe_label(layout, text, icon='NONE'):
    try:
        layout.label(text=text, icon=icon)
    except TypeError:
        layout.label(text=text)


def color_swatch(layout, matname):
    m = bpy.data.materials.get(matname)
    if m is not None:
        layout.prop(m, "diffuse_color", text="")


def draw_elements(layout, sistem):
    for sis, cat, eids in CATS:
        if sis != sistem:
            continue
        box = layout.box()
        safe_label(box, cat, 'TRIA_DOWN')
        g = box.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for eid in eids:
            ed = ELEMS[eid]
            op = safe_op(g, "tesisat.yerlestir", ed['label'], ed['icon'])
            op.eleman = eid


class TS_PT_ana(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Tesisat"
    bl_label = "Tesisat Pro"

    def draw_header(self, context):
        safe_label(self.layout, "", 'TOOL_SETTINGS')

    def draw(self, context):
        l = self.layout
        box = l.box()
        safe_label(box, "Su & Elektrik Tesisatı", 'PLUGIN')
        safe_label(box, f"Yapımcı: {YAPIMCI}", 'USER')
        r = l.row(align=True)
        safe_op(r, "tesisat.kilavuz", "Kılavuz", 'QUESTION')
        o = safe_op(r, "tesisat.gorunurluk", "Su", 'HIDE_OFF')
        o.sistem = 'SU'
        o = safe_op(r, "tesisat.gorunurluk", "Elektrik", 'HIDE_OFF')
        o.sistem = 'ELEC'


class TS_PT_su(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Tesisat"
    bl_label = "Su Tesisatı"
    bl_parent_id = "TS_PT_ana"

    def draw_header(self, context):
        safe_label(self.layout, "", 'MOD_FLUIDSIM')

    def draw(self, context):
        s = context.scene.tesisat
        l = self.layout
        box = l.box()
        col = box.column(align=True)
        r = col.row(align=True)
        r.prop(s, "su_hat", text="")
        color_swatch(r, pipe_mat_name(s.su_hat, s.su_malzeme))
        col.prop(s, "su_olcu", text="")
        col.prop(s, "su_malzeme", text="Malzeme")
        col.prop(s, "su_cap")
        col.prop(s, "su_et")
        r = l.row()
        r.scale_y = 1.7
        o = safe_op(r, "tesisat.hat_ciz", "BORU ÇİZ  (Fare ile)", 'GREASEPENCIL')
        o.sistem = 'SU'
        draw_elements(l, 'SU')


class TS_PT_elektrik(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Tesisat"
    bl_label = "Elektrik Tesisatı"
    bl_parent_id = "TS_PT_ana"

    def draw_header(self, context):
        safe_label(self.layout, "", 'FORCE_CHARGE')

    def draw(self, context):
        s = context.scene.tesisat
        l = self.layout
        box = l.box()
        col = box.column(align=True)
        r = col.row(align=True)
        r.prop(s, "el_hat", text="")
        color_swatch(r, current_profile(s, 'ELEC')['mat'])
        h = s.el_hat
        if h in ('SPIRAL', 'PVC_BORU'):
            col.prop(s, "el_boru_olcu")
        elif h == 'NYM':
            col.prop(s, "el_nym")
        elif h.startswith('NYA'):
            col.prop(s, "el_nya")
        elif h == 'KANAL':
            col.prop(s, "el_kanal")
        elif h == 'TAVA':
            col.prop(s, "el_tava")
        r = l.row()
        r.scale_y = 1.7
        r.alert = True
        o = safe_op(r, "tesisat.hat_ciz", "HAT ÇİZ  (Fare ile)", 'GREASEPENCIL')
        o.sistem = 'ELEC'
        draw_elements(l, 'ELEC')


class TS_PT_ayarlar(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Tesisat"
    bl_label = "Çizim & Yakalama Ayarları"
    bl_parent_id = "TS_PT_ana"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        s = context.scene.tesisat
        l = self.layout
        col = l.column(align=True)
        col.prop(s, "calisma_kotu")
        col.prop(s, "tavan_yuksekligi")
        col.separator()
        r = col.row(align=True)
        r.prop(s, "grid_snap", text="Izgara")
        r.prop(s, "grid_adim", text="")
        r = col.row(align=True)
        r.prop(s, "aci_snap", text="Açı")
        r.prop(s, "aci_adim", text="")
        col.prop(s, "port_snap")
        col.prop(s, "port_px")
        col.prop(s, "port_goster")
        col.separator()
        col.prop(s, "otomatik_dirsek")
        col.prop(s, "dirsek_carpan")
        col.prop(s, "segment")
        col.separator()
        col.prop(s, "yuzeye_yapis")
        col.prop(s, "yukseklik_sabit")
        col.separator()
        col.prop(s, "kollektor_cikis")
        col.prop(s, "radyator_boy")
        col.prop(s, "radyator_yukseklik")
        col.prop(s, "pano_modul")


class TS_PT_araclar(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Tesisat"
    bl_label = "Araçlar & Metraj"
    bl_parent_id = "TS_PT_ana"

    def draw(self, context):
        l = self.layout
        col = l.column(align=True)
        safe_op(col, "tesisat.guncelle", "Seçilileri Güncelle", 'FILE_REFRESH')
        col.separator()
        r = col.row(align=True)
        r.scale_y = 1.3
        safe_op(r, "tesisat.metraj", "Metraj Çıkar", 'SPREADSHEET')
        safe_op(r, "tesisat.csv_disa", "CSV", 'EXPORT')
        ob = context.active_object
        if ob is not None and ob.get("ts_kind"):
            b = l.box()
            safe_label(b, ob.get("ts_label", ob.name), 'INFO')
            if ob.get("ts_kind") == 'PIPE':
                b.label(text=f"Uzunluk: {float(ob.get('ts_len', 0)):.3f} m")


# =============================================================================
#  KAYIT
# =============================================================================
classes = (
    TS_Ayarlar,
    TS_OT_hat_ciz,
    TS_OT_yerlestir,
    TS_OT_guncelle,
    TS_OT_metraj,
    TS_OT_csv,
    TS_OT_gorunurluk,
    TS_OT_kilavuz,
    TS_PT_ana,
    TS_PT_su,
    TS_PT_elektrik,
    TS_PT_ayarlar,
    TS_PT_araclar,
)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.tesisat = PointerProperty(type=TS_Ayarlar)


def unregister():
    del bpy.types.Scene.tesisat
    for c in reversed(classes):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
