# -*- coding: utf-8 -*-
"""
MİMAR ATÖLYESİ  -  Blender için uçtan uca mimari proje eklentisi
-----------------------------------------------------------------
Kurulum: Blender > Edit > Preferences > Add-ons > Install... > bu dosyayı seç > etkinleştir.
Kullanım: 3D görünümde N tuşu > "Mimar" sekmesi.
"""

bl_info = {
    "name": "Mimar Atölyesi",
    "author": "Claude",
    "version": (1, 0, 0),
    "blender": (3, 6, 0),
    "location": "3D Görünüm > Kenar Çubuğu (N) > Mimar",
    "description": "Kat yönetimi, duvar/oda/döşeme çizimi, kapı-pencere, merdiven, çatı, mobilya, "
                   "ölçülendirme, alan cetveli, kamera/render ve DXF çıktısı",
    "category": "Add Mesh",
}

import bpy
import bmesh
import math
import os
import tempfile
from math import radians, degrees, atan2, cos, sin, pi
from mathutils import Vector, geometry
from bpy.props import (BoolProperty, EnumProperty, FloatProperty, IntProperty,
                       StringProperty, CollectionProperty, PointerProperty,
                       FloatVectorProperty)
from bpy.types import PropertyGroup, Operator, Panel, UIList
from bpy_extras import view3d_utils
from bpy_extras.io_utils import ExportHelper
import gpu
import blf
from gpu_extras.batch import batch_for_shader

# =====================================================================
#  SABİTLER: MALZEMELER, ODA TÜRLERİ
# =====================================================================
ODA_TURLERI = {
    "SALON": ("Salon", (0.96, 0.86, 0.66)),
    "YATAK": ("Yatak Odası", (0.80, 0.74, 0.95)),
    "MUTFAK": ("Mutfak", (0.98, 0.78, 0.55)),
    "BANYO": ("Banyo", (0.62, 0.85, 0.95)),
    "WC": ("WC", (0.55, 0.80, 0.88)),
    "BALKON": ("Balkon", (0.75, 0.92, 0.70)),
    "TERAS": ("Teras", (0.65, 0.88, 0.60)),
    "GARAJ": ("Garaj", (0.70, 0.70, 0.72)),
    "KORIDOR": ("Koridor / Hol", (0.95, 0.93, 0.75)),
    "DEPO": ("Depo", (0.80, 0.72, 0.62)),
    "OFIS": ("Çalışma / Ofis", (0.95, 0.75, 0.80)),
    "DIGER": ("Diğer", (0.88, 0.88, 0.88)),
}
ODA_ITEMS = [(k, v[0], "") for k, v in ODA_TURLERI.items()]

MALZEMELER = {
    "Duvar_Siva": ((0.93, 0.91, 0.86, 1), 0.85, 0.0),
    "Tugla": ((0.62, 0.28, 0.20, 1), 0.85, 0.0),
    "Beton": ((0.55, 0.55, 0.57, 1), 0.90, 0.0),
    "Ahsap": ((0.55, 0.36, 0.20, 1), 0.60, 0.0),
    "Parke": ((0.72, 0.52, 0.32, 1), 0.50, 0.0),
    "Cam": ((0.60, 0.80, 0.95, 0.35), 0.05, 0.0),
    "Metal": ((0.72, 0.74, 0.77, 1), 0.30, 1.0),
    "Cati_Kiremit": ((0.70, 0.25, 0.15, 1), 0.70, 0.0),
    "Cim": ((0.30, 0.62, 0.25, 1), 0.90, 0.0),
    "Seramik": ((0.93, 0.95, 0.96, 1), 0.20, 0.0),
    "Granit": ((0.20, 0.20, 0.22, 1), 0.30, 0.0),
    "Kumas_Mavi": ((0.25, 0.40, 0.70, 1), 0.90, 0.0),
    "Kumas_Gri": ((0.50, 0.52, 0.55, 1), 0.90, 0.0),
    "Kumas_Beyaz": ((0.95, 0.95, 0.95, 1), 0.90, 0.0),
    "Siyah": ((0.03, 0.03, 0.03, 1), 0.50, 0.0),
    "Pencere_Cerceve": ((0.96, 0.96, 0.96, 1), 0.40, 0.0),
    "Kapi_Ahsap": ((0.45, 0.28, 0.15, 1), 0.55, 0.0),
    "Toprak": ((0.45, 0.35, 0.25, 1), 0.95, 0.0),
    "Yaprak": ((0.20, 0.55, 0.20, 1), 0.90, 0.0),
    "Gvde": ((0.38, 0.26, 0.16, 1), 0.90, 0.0),
    "Boya_Sari": ((0.95, 0.80, 0.30, 1), 0.80, 0.0),
    "Boya_Kirmizi": ((0.80, 0.20, 0.20, 1), 0.80, 0.0),
    "Boya_Mavi": ((0.30, 0.55, 0.85, 1), 0.80, 0.0),
}
for _k, (_ad, _r) in ODA_TURLERI.items():
    MALZEMELER["Oda_" + _k] = ((_r[0], _r[1], _r[2], 1), 0.6, 0.0)

MALZEME_PANEL = [
    ("Duvar_Siva", "Sıva", 'COLORSET_09_VEC'), ("Tugla", "Tuğla", 'COLORSET_01_VEC'),
    ("Beton", "Beton", 'COLORSET_13_VEC'), ("Ahsap", "Ahşap", 'COLORSET_02_VEC'),
    ("Parke", "Parke", 'COLORSET_03_VEC'), ("Cam", "Cam", 'COLORSET_04_VEC'),
    ("Metal", "Metal", 'COLORSET_13_VEC'), ("Cati_Kiremit", "Kiremit", 'COLORSET_01_VEC'),
    ("Cim", "Çim", 'COLORSET_03_VEC'), ("Seramik", "Seramik", 'COLORSET_04_VEC'),
    ("Granit", "Granit", 'COLORSET_13_VEC'), ("Boya_Sari", "Sarı boya", 'COLORSET_03_VEC'),
    ("Boya_Kirmizi", "Kırmızı boya", 'COLORSET_01_VEC'), ("Boya_Mavi", "Mavi boya", 'COLORSET_04_VEC'),
]

KAPI_TURLERI = ("KAPI", "GIRIS", "BALKON")
AC_ITEMS = [
    ("KAPI", "İç kapı", "0.90 x 2.10"),
    ("GIRIS", "Giriş kapısı", "1.10 x 2.20"),
    ("BALKON", "Balkon kapısı (camlı)", "1.60 x 2.20"),
    ("PENCERE", "Pencere", "1.20 x 1.20, denizlik 0.90"),
    ("KUCUK", "Küçük pencere (banyo)", "0.60 x 0.60, denizlik 1.50"),
    ("VITRIN", "Geniş cam / vitrin", "2.40 x 2.40"),
]
AC_VARSAYILAN = {"KAPI": (0.9, 2.1, 0.0), "GIRIS": (1.1, 2.2, 0.0), "BALKON": (1.6, 2.2, 0.0),
                 "PENCERE": (1.2, 1.2, 0.9), "KUCUK": (0.6, 0.6, 1.5), "VITRIN": (2.4, 2.4, 0.0)}
FR = 0.05  # kasa kalınlığı


def malzeme(ad):
    mat = bpy.data.materials.get(ad)
    if mat:
        return mat
    renk, pur, met = MALZEMELER.get(ad, ((0.8, 0.8, 0.8, 1.0), 0.7, 0.0))
    mat = bpy.data.materials.new(ad)
    mat.use_nodes = True
    try:
        b = mat.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = renk
        b.inputs["Roughness"].default_value = pur
        b.inputs["Metallic"].default_value = met
        b.inputs["Alpha"].default_value = renk[3]
    except Exception:
        pass
    mat.diffuse_color = renk
    if renk[3] < 1.0:
        for ozellik, deger in (("blend_method", 'BLEND'), ("surface_render_method", 'BLENDED')):
            try:
                setattr(mat, ozellik, deger)
            except Exception:
                pass
    return mat


def mesh_malzeme(mesh, adlar):
    mesh.materials.clear()
    for a in adlar:
        mesh.materials.append(malzeme(a))


# =====================================================================
#  ÖZELLİKLER
# =====================================================================
def ac_tur_guncelle(self, context):
    g, y, d = AC_VARSAYILAN[self.ac_tur]
    self.ac_gen, self.ac_yuk, self.ac_den = g, y, d


def oda_tur_guncelle(self, context):
    self.oda_ad = ODA_TURLERI[self.oda_tur][0]


class MimarKat(PropertyGroup):
    name: StringProperty(name="Kat adı", default="Zemin Kat")
    kot: FloatProperty(name="Kot", default=0.0, unit='LENGTH')
    yukseklik: FloatProperty(name="Kat yüksekliği", default=3.0, min=0.5, max=20.0, unit='LENGTH')
    kol: StringProperty()


class MimarEvBolum(PropertyGroup):
    tur: EnumProperty(name="Tür", items=ODA_ITEMS, default="SALON")
    ad: StringProperty(name="Ad", default="Salon")
    alan: FloatProperty(name="Alan (m²)", default=20.0, min=1.0, max=500.0)


class MimarAyar(PropertyGroup):
    katlar: CollectionProperty(type=MimarKat)
    kat_indeks: IntProperty(default=0)
    ev_bolumler: CollectionProperty(type=MimarEvBolum)
    ev_indeks: IntProperty(default=0)
    ev_alan: FloatProperty(name="Kat başına toplam alan (m²)", default=150.0, min=20.0, max=5000.0)
    ev_oran: FloatProperty(name="En/boy oranı", default=1.4, min=0.5, max=4.0)
    ev_kat: IntProperty(name="Kat sayısı", default=1, min=1, max=10)
    ev_dis_t: FloatProperty(name="Dış duvar kalınlığı", default=0.25, min=0.1, max=0.6, unit='LENGTH')
    ev_ic_t: FloatProperty(name="İç duvar kalınlığı", default=0.15, min=0.07, max=0.4, unit='LENGTH')
    ev_merdiven: BoolProperty(name="Katlar arası merdiven", default=True)
    ev_cati: BoolProperty(name="Çatı ekle", default=True)
    kat_yuksekligi: FloatProperty(name="Yeni kat yüksekliği", default=3.0, min=1.0, max=10.0, unit='LENGTH')
    plak: FloatProperty(name="Döşeme kalınlığı", default=0.2, min=0.05, max=1.0, unit='LENGTH')
    izgara_acik: BoolProperty(name="Izgaraya yakala", default=True)
    izgara: FloatProperty(name="Izgara", default=0.1, min=0.01, max=2.0, unit='LENGTH')
    ort_kilit: BoolProperty(name="Dik açı kilidi (O)", default=True)
    # duvar
    duvar_kalinlik: FloatProperty(name="Duvar kalınlığı", default=0.2, min=0.05, max=1.0, unit='LENGTH')
    duvar_yukseklik_oto: BoolProperty(name="Yükseklik kata göre", default=True)
    duvar_yukseklik: FloatProperty(name="Duvar yüksekliği", default=2.8, min=0.5, max=20.0, unit='LENGTH')
    duvar_mat: EnumProperty(name="Duvar malzemesi", default="Duvar_Siva",
                            items=[("Duvar_Siva", "Sıva", ""), ("Tugla", "Tuğla", ""),
                                   ("Beton", "Beton", ""), ("Ahsap", "Ahşap", "")])
    # oda
    oda_ad: StringProperty(name="Oda adı", default="Salon")
    oda_tur: EnumProperty(name="Oda türü", items=ODA_ITEMS, default="SALON", update=oda_tur_guncelle)
    oda_en: FloatProperty(name="Net en", default=4.0, min=0.5, unit='LENGTH')
    oda_boy: FloatProperty(name="Net boy", default=5.0, min=0.5, unit='LENGTH')
    oda_duvar: BoolProperty(name="Duvarlarıyla birlikte", default=True)
    # kapı pencere
    ac_tur: EnumProperty(name="Tür", items=AC_ITEMS, default="KAPI", update=ac_tur_guncelle)
    ac_gen: FloatProperty(name="Genişlik", default=0.9, min=0.2, max=6.0, unit='LENGTH')
    ac_yuk: FloatProperty(name="Yükseklik", default=2.1, min=0.2, max=4.0, unit='LENGTH')
    ac_den: FloatProperty(name="Denizlik (zeminden)", default=0.0, min=0.0, max=3.0, unit='LENGTH')
    ac_yon: BoolProperty(name="Açılma yönünü ters çevir", default=False)
    ac_mentese: BoolProperty(name="Menteşe sağda", default=False)
    # kolon, kiriş, korkuluk
    kolon_sekil: EnumProperty(name="Kolon", items=[("KARE", "Kare", ""), ("DAIRE", "Daire", "")], default="KARE")
    kolon_boy: FloatProperty(name="Kolon ölçüsü", default=0.4, min=0.1, max=2.0, unit='LENGTH')
    kiris_gen: FloatProperty(name="Kiriş genişliği", default=0.3, min=0.1, max=1.0, unit='LENGTH')
    kiris_yuk: FloatProperty(name="Kiriş yüksekliği", default=0.5, min=0.1, max=1.5, unit='LENGTH')
    korkuluk_yuk: FloatProperty(name="Korkuluk yüksekliği", default=1.0, min=0.5, max=2.0, unit='LENGTH')
    # aks
    aks_nx: IntProperty(name="X yönü aks sayısı", default=4, min=2, max=30)
    aks_ny: IntProperty(name="Y yönü aks sayısı", default=3, min=2, max=30)
    aks_ax: FloatProperty(name="X açıklığı", default=4.0, min=0.5, unit='LENGTH')
    aks_ay: FloatProperty(name="Y açıklığı", default=4.0, min=0.5, unit='LENGTH')
    aks_kolon: BoolProperty(name="Kesişimlere kolon koy", default=True)
    # merdiven
    mer_tur: EnumProperty(name="Merdiven", default="DUZ",
                          items=[("DUZ", "Düz", ""), ("L_SOL", "L (sola dönüşlü)", ""),
                                 ("L_SAG", "L (sağa dönüşlü)", ""), ("U", "U (iki kollu)", "")])
    mer_gen: FloatProperty(name="Kol genişliği", default=1.1, min=0.6, max=3.0, unit='LENGTH')
    mer_riht: FloatProperty(name="Rıht (hedef)", default=0.17, min=0.1, max=0.25, unit='LENGTH')
    mer_der: FloatProperty(name="Basamak derinliği", default=0.28, min=0.15, max=0.5, unit='LENGTH')
    mer_aci: FloatProperty(name="Döndür (derece)", default=0.0, min=-360, max=360)
    # çatı
    cati_tur: EnumProperty(name="Çatı", default="BESIK",
                           items=[("BESIK", "Beşik (iki yöne)", ""), ("KIRMA", "Kırma (dört yöne)", ""),
                                  ("TEK", "Tek eğimli", ""), ("DUZ", "Düz teras (akrotorlu)", "")])
    cati_egim: FloatProperty(name="Eğim (derece)", default=30.0, min=3.0, max=60.0)
    cati_sacak: FloatProperty(name="Saçak", default=0.5, min=0.0, max=3.0, unit='LENGTH')
    cati_kalinlik: FloatProperty(name="Çatı kalınlığı", default=0.15, min=0.05, max=1.0, unit='LENGTH')
    # mobilya
    mob_aci: FloatProperty(name="Döndür (derece)", default=0.0, min=-360, max=360)
    # ölçü
    olcu_ofset: FloatProperty(name="Ölçü çizgisi mesafesi", default=0.6, min=-5.0, max=5.0, unit='LENGTH')
    yazi_boyut: FloatProperty(name="Yazı boyu", default=0.25, min=0.05, max=2.0, unit='LENGTH')
    # çıktı
    kesit_yon: EnumProperty(name="Kesit düzlemi", default="Y",
                            items=[("Y", "X yönünde kesit (Y'ye dik)", ""), ("X", "Y yönünde kesit (X'e dik)", "")])
    kesit_ters: BoolProperty(name="Bakış yönünü ters çevir", default=False)
    plan_kesit_h: FloatProperty(name="Plan kesit yüksekliği", default=1.2, min=0.3, max=5.0, unit='LENGTH')
    goz_yon: FloatProperty(name="Bakış yönü (derece)", default=0.0, min=-360, max=360)
    gunes_az: FloatProperty(name="Güneş yönü (kuzeyden, derece)", default=135.0, min=0, max=360)
    gunes_yuk: FloatProperty(name="Güneş yüksekliği (derece)", default=45.0, min=2, max=90)
    gunes_guc: FloatProperty(name="Güneş gücü", default=3.0, min=0.0, max=20.0)
    gokyuzu: FloatVectorProperty(name="Gökyüzü rengi", subtype='COLOR', size=3, min=0, max=1,
                                 default=(0.55, 0.72, 0.92))
    motor: EnumProperty(name="Render motoru", default="EEVEE",
                        items=[("EEVEE", "EEVEE (hızlı)", ""), ("CYCLES", "Cycles (gerçekçi)", "")])
    cizgili: BoolProperty(name="Mimari çizgi (Freestyle)", default=False)
    render_dizin: StringProperty(name="Çıktı klasörü", subtype='DIR_PATH', default="//render/")
    dxf_birim: EnumProperty(name="DXF birimi", default="CM",
                            items=[("M", "Metre", ""), ("CM", "Santimetre", ""), ("MM", "Milimetre", "")])
    dxf_kat: EnumProperty(name="DXF katları", default="AKTIF",
                          items=[("AKTIF", "Sadece aktif kat", ""), ("HEPSI", "Tüm katlar (yan yana)", "")])


# =====================================================================
#  YARDIMCILAR: KAT, KOLEKSİYON, GEOMETRİ
# =====================================================================
def kok_koleksiyon(scene, ad="MIMAR_PROJE"):
    col = bpy.data.collections.get(ad)
    if col is None:
        col = bpy.data.collections.new(ad)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def aktif_kat(context):
    m = context.scene.mimar
    if len(m.katlar) == 0:
        k = m.katlar.add()
        k.name = "Zemin Kat"
        k.kot = 0.0
        k.yukseklik = m.kat_yuksekligi
        m.kat_indeks = 0
    m.kat_indeks = min(max(m.kat_indeks, 0), len(m.katlar) - 1)
    return m.katlar[m.kat_indeks]


def kat_koleksiyonu(context, kat=None):
    kat = kat or aktif_kat(context)
    col = bpy.data.collections.get(kat.kol) if kat.kol else None
    if col is None:
        col = bpy.data.collections.new("Kat: " + kat.name)
        kat.kol = col.name
    kok = kok_koleksiyon(context.scene)
    if col.name not in kok.children:
        kok.children.link(col)
    return col


def kat_nesneleri(kat):
    col = bpy.data.collections.get(kat.kol) if kat.kol else None
    return list(col.all_objects) if col else []


def duvar_yuksekligi(context):
    m = context.scene.mimar
    if m.duvar_yukseklik_oto:
        return max(0.5, aktif_kat(context).yukseklik - m.plak)
    return m.duvar_yukseklik


def prizma(bm, pts, z0, z1, mat=0):
    n = len(pts)
    alt = [bm.verts.new((p[0], p[1], z0)) for p in pts]
    ust = [bm.verts.new((p[0], p[1], z1)) for p in pts]
    fs = [bm.faces.new(alt), bm.faces.new(ust)]
    for i in range(n):
        fs.append(bm.faces.new((alt[i], alt[(i + 1) % n], ust[(i + 1) % n], ust[i])))
    for f in fs:
        f.material_index = mat


def kutu(bm, x0, y0, z0, x1, y1, z1, mat=0):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    prizma(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat)


def segment_kutusu(bm, a, b, gen, z0, z1, mat=0):
    d = b - a
    if d.length < 1e-6:
        return
    u = d.normalized()
    n = Vector((-u.y, u.x, 0.0)) * (gen / 2.0)
    prizma(bm, [a - n, b - n, b + n, a + n], z0, z1, mat)


def bm_mesh(bm, mesh):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def plak_mesh(mesh, pts, z0, z1):
    bm = bmesh.new()
    prizma(bm, pts, z0, z1)
    bm_mesh(bm, mesh)


def nesne_ekle(context, ad, mesh, loc=(0, 0, 0), rot=0.0, tip=None, col=None):
    obj = bpy.data.objects.new(ad, mesh)
    obj.location = loc
    obj.rotation_euler.z = rot
    (col or kat_koleksiyonu(context)).objects.link(obj)
    if tip:
        obj["mimar_tip"] = tip
    obj["mimar_kat"] = aktif_kat(context).name
    return obj


def poligon_alan_isaretli(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        s += a.x * b.y - b.x * a.y
    return s / 2.0


def poligon_merkez(pts):
    a = poligon_alan_isaretli(pts)
    if abs(a) < 1e-9:
        s = Vector((0, 0, 0))
        for p in pts:
            s += p
        return s / max(1, len(pts))
    cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        c = p.x * q.y - q.x * p.y
        cx += (p.x + q.x) * c
        cy += (p.y + q.y) * c
    return Vector((cx / (6 * a), cy / (6 * a), 0.0))


def poligon_ofset(pts, d):
    """CCW poligonu d kadar dışa öteler (köşe birleşimli)."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1 = (p1 - p0)
        e2 = (p2 - p1)
        if e1.length < 1e-9 or e2.length < 1e-9:
            out.append(p1.copy())
            continue
        e1.normalize()
        e2.normalize()
        n1 = Vector((e1.y, -e1.x, 0.0))
        n2 = Vector((e2.y, -e2.x, 0.0))
        k = 1.0 + n1.dot(n2)
        if k < 1e-3:
            out.append(p1 + n1 * d)
        else:
            out.append(p1 + (n1 + n2) * (d / k))
    return out


def temiz_noktalar(pts):
    out = []
    for p in pts:
        q = Vector((p.x, p.y, 0.0))
        if not out or (q - out[-1]).length > 1e-6:
            out.append(q)
    if len(out) > 1 and (out[0] - out[-1]).length < 1e-6:
        out.pop()
    return out


def bbox_dunya(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
            mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
    return mn, mx


def yazi_olustur(context, govde, loc, boyut=0.25, rot=0.0, ad="Yazi"):
    c = bpy.data.curves.new(ad, 'FONT')
    c.body = govde
    c.size = boyut
    c.align_x = 'CENTER'
    c.align_y = 'CENTER'
    c.materials.append(malzeme("Siyah"))
    o = bpy.data.objects.new(ad, c)
    o.location = loc
    o.rotation_euler.z = rot
    kat_koleksiyonu(context).objects.link(o)
    o["mimar_tip"] = "yazi"
    o["mimar_kat"] = aktif_kat(context).name
    return o


def kenar_nesnesi(context, ad, noktalar, kenarlar, tip, loc=(0, 0, 0)):
    mesh = bpy.data.meshes.new(ad)
    mesh.from_pydata(noktalar, kenarlar, [])
    mesh.update()
    return nesne_ekle(context, ad, mesh, loc=loc, tip=tip)


# =====================================================================
#  ELEMAN ÜRETİMİ: DUVAR, KOLON, KİRİŞ, DÖŞEME, ODA, ÖLÇÜ ...
# =====================================================================
def duvar_mesh_yaz(mesh, L, t, h, e0, e1):
    mesh.clear_geometry()
    bm = bmesh.new()
    kutu(bm, -e0, -t / 2, 0, L + e1, t / 2, h)
    bm_mesh(bm, mesh)


def duvar_olustur(context, p1, p2, t, h, kot, e0=0.0, e1=0.0, ad="Duvar", tip="duvar",
                  mat=None, z_ofset=0.0):
    d = p2 - p1
    L = d.length
    if L < 0.02:
        return None
    mesh = bpy.data.meshes.new(ad)
    duvar_mesh_yaz(mesh, L, t, h, e0, e1)
    mesh.materials.append(malzeme(mat or context.scene.mimar.duvar_mat))
    obj = nesne_ekle(context, ad, mesh, loc=(p1.x, p1.y, kot + z_ofset), rot=atan2(d.y, d.x), tip=tip)
    obj["mimar_uzunluk"] = L
    obj["mimar_kalinlik"] = t
    obj["mimar_yukseklik"] = h
    obj["mimar_e0"] = e0
    obj["mimar_e1"] = e1
    return obj


def zincir_olustur(context, pts, kapali, t, h, kot, ad, tip, mat=None, z_ofset=0.0):
    n = len(pts)
    seg = n if kapali else n - 1
    sonuc = []
    for i in range(seg):
        a, b = pts[i], pts[(i + 1) % n]
        e0 = t / 2 if (i > 0 or kapali) else 0.0
        e1 = t / 2 if (i < seg - 1 or kapali) else 0.0
        o = duvar_olustur(context, a, b, t, h, kot, e0, e1, ad=ad, tip=tip, mat=mat, z_ofset=z_ofset)
        if o:
            sonuc.append(o)
    return sonuc


def duvar_zinciri(context, pts, kapali):
    m = context.scene.mimar
    kat = aktif_kat(context)
    return zincir_olustur(context, pts, kapali, m.duvar_kalinlik, duvar_yuksekligi(context),
                          kat.kot, "Duvar", "duvar")


def kiris_zinciri(context, pts):
    m = context.scene.mimar
    kat = aktif_kat(context)
    h = duvar_yuksekligi(context)
    z0 = h - m.kiris_yuk
    return zincir_olustur(context, pts, False, m.kiris_gen, m.kiris_yuk, kat.kot, "Kiris", "kiris",
                          mat="Beton", z_ofset=z0)


def doseme_poligon(context, pts, ad="Doseme"):
    m = context.scene.mimar
    kat = aktif_kat(context)
    pts = temiz_noktalar(pts)
    if len(pts) < 3:
        return None
    if poligon_alan_isaretli(pts) < 0:
        pts.reverse()
    mesh = bpy.data.meshes.new(ad)
    plak_mesh(mesh, pts, kat.kot - m.plak, kat.kot)
    mesh_malzeme(mesh, ["Beton"])
    obj = nesne_ekle(context, ad, mesh, tip="doseme")
    obj["mimar_alan"] = abs(poligon_alan_isaretli(pts))
    return obj


def oda_poligon(context, pts, ad, tur, duvar=True):
    m = context.scene.mimar
    kat = aktif_kat(context)
    pts = temiz_noktalar(pts)
    if len(pts) < 3:
        return None
    if poligon_alan_isaretli(pts) < 0:
        pts.reverse()
    alan = abs(poligon_alan_isaretli(pts))
    mesh = bpy.data.meshes.new("Oda_" + ad)
    plak_mesh(mesh, pts, kat.kot, kat.kot + 0.03)
    mesh_malzeme(mesh, ["Oda_" + tur])
    obj = nesne_ekle(context, "Oda_" + ad, mesh, tip="oda")
    obj["mimar_alan"] = alan
    obj["mimar_ad"] = ad
    obj["mimar_tur"] = tur
    c = poligon_merkez(pts)
    yazi_olustur(context, "%s\n%.2f m²" % (ad, alan), (c.x, c.y, kat.kot + 0.06), m.yazi_boyut,
                 ad="Etiket_" + ad)
    if duvar:
        dis = poligon_ofset(pts, m.duvar_kalinlik / 2.0)
        zincir_olustur(context, dis, True, m.duvar_kalinlik, duvar_yuksekligi(context), kat.kot,
                       "Duvar", "duvar")
    return obj


def olcu_olustur(context, a, b):
    m = context.scene.mimar
    kat = aktif_kat(context)
    d = b - a
    L = d.length
    if L < 1e-3:
        return None
    u = d / L
    n = Vector((-u.y, u.x, 0.0))
    o = m.olcu_ofset
    sg = 1.0 if o >= 0 else -1.0
    a2, b2 = a + n * o, b + n * o
    z = kat.kot + 0.04
    verts, edges = [], []

    def V(p):
        verts.append((p.x, p.y, z))
        return len(verts) - 1

    ia, ib = V(a2), V(b2)
    edges.append((ia, ib))
    for p, q in ((a, a2), (b, b2)):
        edges.append((V(p + n * 0.1 * sg), V(q + n * 0.15 * sg)))
        edges.append((V(q - u * 0.08 - n * 0.08), V(q + u * 0.08 + n * 0.08)))
    obj = kenar_nesnesi(context, "Olcu", verts, edges, "olcu")
    mid = (a2 + b2) / 2 + n * 0.18 * sg
    ang = atan2(u.y, u.x)
    if ang > pi / 2 + 1e-6 or ang < -pi / 2 - 1e-6:
        ang += pi
    yazi_olustur(context, "%.2f" % L, (mid.x, mid.y, z), m.yazi_boyut, rot=ang, ad="OlcuYazi")
    return obj


def korkuluk_olustur(context, pts):
    m = context.scene.mimar
    kat = aktif_kat(context)
    h = m.korkuluk_yuk
    bm = bmesh.new()
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = (b - a).length
        if L < 0.05:
            continue
        adet = max(1, int(L / 0.12))
        u = (b - a) / L
        for k in range(adet + 1):
            p = a + u * (L * k / adet)
            kutu(bm, p.x - 0.015, p.y - 0.015, 0.0, p.x + 0.015, p.y + 0.015, h - 0.05, 0)
        segment_kutusu(bm, a, b, 0.05, h - 0.05, h, 0)
        segment_kutusu(bm, a, b, 0.03, 0.0, 0.05, 0)
    mesh = bpy.data.meshes.new("Korkuluk")
    bm_mesh(bm, mesh)
    mesh_malzeme(mesh, ["Metal"])
    return nesne_ekle(context, "Korkuluk", mesh, loc=(0, 0, kat.kot), tip="korkuluk")


def kolon_olustur(context, loc, boy, sekil, h=None):
    kat = aktif_kat(context)
    h = h or duvar_yuksekligi(context)
    bm = bmesh.new()
    if sekil == "KARE":
        kutu(bm, -boy / 2, -boy / 2, 0, boy / 2, boy / 2, h)
    else:
        try:
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24,
                                  radius1=boy / 2, radius2=boy / 2, depth=h)
        except TypeError:
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24,
                                  diameter1=boy, diameter2=boy, depth=h)
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts[:])
    mesh = bpy.data.meshes.new("Kolon")
    bm_mesh(bm, mesh)
    mesh_malzeme(mesh, ["Beton"])
    return nesne_ekle(context, "Kolon", mesh, loc=(loc.x, loc.y, kat.kot), tip="kolon")


def uret(context, mod, pts, kapali):
    m = context.scene.mimar
    if mod == 'DUVAR':
        duvar_zinciri(context, pts, kapali)
    elif mod == 'KIRIS':
        kiris_zinciri(context, pts)
    elif mod == 'DOSEME':
        doseme_poligon(context, pts)
    elif mod == 'ODA':
        oda_poligon(context, pts, m.oda_ad, m.oda_tur, m.oda_duvar)
    elif mod == 'KORKULUK':
        korkuluk_olustur(context, pts)


# =====================================================================
#  KAPI / PENCERE
# =====================================================================
def kesici_mesh_yaz(mesh, w, h, t):
    mesh.clear_geometry()
    bm = bmesh.new()
    kutu(bm, -w / 2, -(t / 2 + 0.05), 0, w / 2, t / 2 + 0.05, h)
    bm_mesh(bm, mesh)


def donanim_mesh_yaz(mesh, tur, w, h, t, yon, mentese):
    mesh.clear_geometry()
    bm = bmesh.new()
    C, K, G = 0, 1, 2  # çerçeve, kanat, cam
    kapi = tur in KAPI_TURLERI
    if kapi:
        kutu(bm, -w / 2, -t / 2, 0, -w / 2 + FR, t / 2, h, C)
        kutu(bm, w / 2 - FR, -t / 2, 0, w / 2, t / 2, h, C)
        kutu(bm, -w / 2 + FR, -t / 2, h - FR, w / 2 - FR, t / 2, h, C)
        if tur == "BALKON":
            kutu(bm, -w / 2 + FR, -0.025, 0.0, w / 2 - FR, 0.025, h - FR, C)
            kutu(bm, -w / 2 + FR + 0.08, -0.008, 0.08, w / 2 - FR - 0.08, 0.008, h - FR - 0.08, G)
        else:
            kutu(bm, -w / 2 + FR, -0.022, 0.0, w / 2 - FR, 0.022, h - FR, K)
        # plan sembolü (kanat + yay), 2D çizgi
        sy = -1.0 if yon else 1.0
        hx = (w / 2 - FR) if mentese else (-w / 2 + FR)
        wl = w - 2 * FR
        base = pi if mentese else 0.0
        acik = base + (pi / 2) * (-sy if mentese else sy)
        z = 0.012
        v0 = bm.verts.new((hx, 0, z))
        v1 = bm.verts.new((hx, sy * wl, z))
        bm.edges.new((v0, v1))
        onceki = bm.verts.new((hx + cos(base) * wl, sin(base) * wl, z))
        bm.edges.new((v0, onceki))
        for k in range(1, 13):
            ang = base + (acik - base) * k / 12.0
            v = bm.verts.new((hx + cos(ang) * wl, sin(ang) * wl, z))
            bm.edges.new((onceki, v))
            onceki = v
    else:
        kutu(bm, -w / 2, -t / 2, 0, -w / 2 + FR, t / 2, h, C)
        kutu(bm, w / 2 - FR, -t / 2, 0, w / 2, t / 2, h, C)
        kutu(bm, -w / 2 + FR, -t / 2, 0, w / 2 - FR, t / 2, FR, C)
        kutu(bm, -w / 2 + FR, -t / 2, h - FR, w / 2 - FR, t / 2, h, C)
        kutu(bm, -w / 2 + FR, -0.006, FR, w / 2 - FR, 0.006, h - FR, G)
        if w > 1.5:
            kutu(bm, -0.025, -0.02, FR, 0.025, 0.02, h - FR, C)
        kutu(bm, -w / 2 - 0.04, -t / 2 - 0.05, -0.03, w / 2 + 0.04, t / 2 + 0.05, 0.0, C)
    bm_mesh(bm, mesh)
    mesh_malzeme(mesh, ["Pencere_Cerceve", "Kapi_Ahsap", "Cam"])


def acilim_ekle(context, duvar, x_lokal):
    m = context.scene.mimar
    w, h, den = m.ac_gen, m.ac_yuk, m.ac_den
    L = duvar.get("mimar_uzunluk", 0.0)
    t = duvar.get("mimar_kalinlik", 0.2)
    if L < w + 0.1:
        return None
    x = min(max(x_lokal, w / 2 + 0.05), L - w / 2 - 0.05)
    g = 0.05
    x = round(x / g) * g
    col = duvar.users_collection[0] if duvar.users_collection else kat_koleksiyonu(context)
    kapi = m.ac_tur in KAPI_TURLERI
    ad = "Kapi" if kapi else "Pencere"
    # kesici
    kmesh = bpy.data.meshes.new(ad + "_kesici")
    kesici_mesh_yaz(kmesh, w, h, t)
    kes = bpy.data.objects.new(ad + "_kesici", kmesh)
    col.objects.link(kes)
    kes.parent = duvar
    kes.location = (x, 0, den)
    kes.display_type = 'WIRE'
    kes.hide_render = True
    kes["mimar_tip"] = "kesici"
    kes["mimar_w"], kes["mimar_h"] = w, h
    # donanım
    dmesh = bpy.data.meshes.new(ad)
    donanim_mesh_yaz(dmesh, m.ac_tur, w, h, t, m.ac_yon, m.ac_mentese)
    don = bpy.data.objects.new(ad, dmesh)
    col.objects.link(don)
    don.parent = duvar
    don.location = (x, 0, den)
    don["mimar_tip"] = "kapi" if kapi else "pencere"
    don["mimar_tur"] = m.ac_tur
    don["mimar_w"], don["mimar_h"], don["mimar_t"] = w, h, t
    don["mimar_yon"] = int(m.ac_yon)
    don["mimar_mentese"] = int(m.ac_mentese)
    don["mimar_kesici"] = kes
    kes["mimar_donanim"] = don
    # boolean
    mod = duvar.modifiers.new("Acilim_" + kes.name, 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = kes
    try:
        mod.solver = 'EXACT'
    except Exception:
        pass
    return don


def acilim_yenile(duvar):
    t = duvar.get("mimar_kalinlik", 0.2)
    for ch in duvar.children:
        tip = ch.get("mimar_tip")
        if tip == "kesici":
            kesici_mesh_yaz(ch.data, ch["mimar_w"], ch["mimar_h"], t)
        elif tip in ("kapi", "pencere"):
            ch["mimar_t"] = t
            donanim_mesh_yaz(ch.data, ch["mimar_tur"], ch["mimar_w"], ch["mimar_h"], t,
                             bool(ch.get("mimar_yon", 0)), bool(ch.get("mimar_mentese", 0)))


# =====================================================================
#  ÇİZİM MODAL OPERATÖRÜ (duvar, oda, döşeme, kiriş, ölçü, korkuluk)
# =====================================================================
NAV = {'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE', 'WHEELINMOUSE', 'WHEELOUTMOUSE',
       'TRACKPADPAN', 'TRACKPADZOOM', 'MOUSEROTATE', 'MOUSEPAN', 'MOUSEZOOM'}
_SHADER = None


def _shader():
    global _SHADER
    if _SHADER is None:
        for ad in ('UNIFORM_COLOR', '3D_UNIFORM_COLOR'):
            try:
                _SHADER = gpu.shader.from_builtin(ad)
                break
            except Exception:
                continue
    return _SHADER


def _yazi_boyut(n):
    try:
        blf.size(0, n)
    except TypeError:
        blf.size(0, n, 72)


def zemin_noktasi(context, event, z):
    region, rv3d = context.region, context.region_data
    co = (event.mouse_region_x, event.mouse_region_y)
    o = view3d_utils.region_2d_to_origin_3d(region, rv3d, co)
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, co)
    hit = geometry.intersect_line_plane(o, o + d * 5000.0, Vector((0, 0, z)), Vector((0, 0, 1)))
    if hit is None or abs(hit.x) > 20000 or abs(hit.y) > 20000:
        return None
    return hit


def _ciz3d(op):
    try:
        sh = _shader()
        pts = list(op.noktalar)
        if op.cur is not None:
            pts.append(op.cur)
        if not pts or sh is None:
            return
        z = op.kot + 0.02
        gpu.state.blend_set('ALPHA')
        gpu.state.line_width_set(2.5)

        def cizgi(liste, renk, mod='LINE_STRIP'):
            coords = [(p.x, p.y, z) for p in liste]
            b = batch_for_shader(sh, mod, {"pos": coords})
            sh.bind()
            sh.uniform_float("color", renk)
            b.draw(sh)

        cizgi(pts, (1.0, 0.8, 0.1, 1.0))
        if op.mod in ('ODA', 'DOSEME') and len(pts) >= 3:
            cizgi([pts[-1], pts[0]], (1.0, 0.8, 0.1, 0.5))
        if op.mod in ('DUVAR', 'KIRIS') and len(pts) >= 2:
            t = op.kalinlik / 2.0
            for i in range(len(pts) - 1):
                d = pts[i + 1] - pts[i]
                if d.length < 1e-6:
                    continue
                u = d.normalized()
                n = Vector((-u.y, u.x, 0)) * t
                cizgi([pts[i] + n, pts[i + 1] + n], (0.4, 0.9, 1.0, 0.9))
                cizgi([pts[i] - n, pts[i + 1] - n], (0.4, 0.9, 1.0, 0.9))
        gpu.state.point_size_set(9.0)
        cizgi(pts, (1.0, 0.2, 0.2, 1.0), 'POINTS')
        gpu.state.line_width_set(1.0)
        gpu.state.blend_set('NONE')
    except Exception:
        pass


def _ciz_yazi(op):
    try:
        ctx = bpy.context
        region, rv3d = ctx.region, ctx.region_data
        if op.cur is None or not op.noktalar:
            return
        son = op.noktalar[-1]
        p = op.hedef()
        d = p - son
        s = "%.2f m   %.0f°" % (d.length, degrees(atan2(d.y, d.x)))
        if op.yazi:
            s = "[ %s ] m" % op.yazi
        orta = (son + p) / 2
        xy = view3d_utils.location_3d_to_region_2d(region, rv3d, Vector((orta.x, orta.y, op.kot)))
        if xy is None:
            return
        _yazi_boyut(16)
        blf.color(0, 1.0, 0.95, 0.3, 1.0)
        blf.position(0, xy.x + 10, xy.y + 10, 0)
        blf.draw(0, s)
        if op.mod in ('ODA', 'DOSEME') and len(op.noktalar) >= 2:
            pl = temiz_noktalar(list(op.noktalar) + [p])
            if len(pl) >= 3:
                blf.color(0, 0.5, 1.0, 0.6, 1.0)
                blf.position(0, xy.x + 10, xy.y - 12, 0)
                blf.draw(0, "Alan: %.2f m²" % abs(poligon_alan_isaretli(pl)))
    except Exception:
        pass


YARDIM = {
    'DUVAR': "DUVAR: Sol tık=nokta | rakam+Enter=uzunluk(m) | C=kapat | O=dik açı | G=ızgara | Sağ tık/Enter=bitir | Esc=iptal",
    'ODA': "ODA: köşeleri tıkla (iç net ölçü) | rakam+Enter=uzunluk | Sağ tık/Enter=bitir | Esc=iptal",
    'DOSEME': "DÖŞEME: köşeleri tıkla | rakam+Enter=uzunluk | Sağ tık/Enter=bitir | Esc=iptal",
    'KIRIS': "KİRİŞ: noktaları tıkla | rakam+Enter=uzunluk | Sağ tık/Enter=bitir | Esc=iptal",
    'OLCU': "ÖLÇÜ: iki nokta tıkla, ölçü oluşur | Sağ tık=bitir | Esc=iptal",
    'KORKULUK': "KORKULUK: noktaları tıkla | rakam+Enter=uzunluk | Sağ tık/Enter=bitir | Esc=iptal",
}


class MIMAR_OT_ciz(Operator):
    bl_idname = "mimar.ciz"
    bl_label = "Çiz"
    bl_options = {'REGISTER', 'UNDO'}
    mod: EnumProperty(items=[("DUVAR", "Duvar", ""), ("ODA", "Oda", ""), ("DOSEME", "Döşeme", ""),
                             ("KIRIS", "Kiriş", ""), ("OLCU", "Ölçü", ""), ("KORKULUK", "Korkuluk", "")])

    def invoke(self, context, event):
        if context.space_data is None or context.space_data.type != 'VIEW_3D':
            self.report({'WARNING'}, "Bu araç 3D görünümde çalışır")
            return {'CANCELLED'}
        m = context.scene.mimar
        kat = aktif_kat(context)
        self.noktalar = []
        self.cur = None
        self.yazi = ""
        self.ort = m.ort_kilit
        self.kot = kat.kot
        self.kalinlik = m.kiris_gen if self.mod == 'KIRIS' else m.duvar_kalinlik
        self.olustu = 0
        self.uclar = []
        for o in kat_nesneleri(kat):
            if o.get("mimar_tip") == "duvar":
                L = o.get("mimar_uzunluk", 0.0)
                a = Vector((o.location.x, o.location.y, 0))
                ang = o.rotation_euler.z
                self.uclar.append(a)
                self.uclar.append(a + Vector((cos(ang), sin(ang), 0)) * L)
        self.h1 = bpy.types.SpaceView3D.draw_handler_add(_ciz3d, (self,), 'WINDOW', 'POST_VIEW')
        self.h2 = bpy.types.SpaceView3D.draw_handler_add(_ciz_yazi, (self,), 'WINDOW', 'POST_PIXEL')
        context.window_manager.modal_handler_add(self)
        context.workspace.status_text_set(YARDIM[self.mod])
        context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    # ---- yardımcılar
    def temizle(self, context):
        try:
            bpy.types.SpaceView3D.draw_handler_remove(self.h1, 'WINDOW')
            bpy.types.SpaceView3D.draw_handler_remove(self.h2, 'WINDOW')
        except Exception:
            pass
        try:
            context.workspace.status_text_set(None)
        except Exception:
            pass
        if context.area:
            context.area.tag_redraw()

    def guncelle(self, context, event):
        p = zemin_noktasi(context, event, self.kot)
        if p is None:
            return
        m = context.scene.mimar
        p = Vector((p.x, p.y, 0.0))
        rv3d = context.region_data
        yaricap = min(0.4, max(0.03, rv3d.view_distance * 0.015))
        for q in self.uclar + self.noktalar:
            if (q - p).length < yaricap:
                self.cur = q.copy()
                return
        if m.izgara_acik:
            g = m.izgara
            p.x = round(p.x / g) * g
            p.y = round(p.y / g) * g
        if self.noktalar and self.ort:
            son = self.noktalar[-1]
            d = p - son
            if abs(d.x) >= abs(d.y):
                p.y = son.y
            else:
                p.x = son.x
        self.cur = p

    def hedef(self):
        if self.cur is None:
            return None
        if self.noktalar and self.yazi:
            try:
                L = float(self.yazi.replace(",", "."))
            except ValueError:
                L = 0.0
            if L > 0:
                son = self.noktalar[-1]
                d = self.cur - son
                if d.length < 1e-6:
                    d = Vector((1, 0, 0))
                return son + d.normalized() * L
        return self.cur

    def nokta_ekle(self, context):
        p = self.hedef()
        if p is None:
            return {'RUNNING_MODAL'}
        if self.noktalar and (p - self.noktalar[-1]).length < 0.01:
            return {'RUNNING_MODAL'}
        self.noktalar.append(p.copy())
        self.yazi = ""
        if self.mod == 'OLCU' and len(self.noktalar) == 2:
            olcu_olustur(context, self.noktalar[0], self.noktalar[1])
            self.olustu += 1
            self.noktalar = [self.noktalar[1]]
        return {'RUNNING_MODAL'}

    def bitir(self, context, kapali=False):
        n = len(self.noktalar)
        gerek = {'DUVAR': 2, 'KIRIS': 2, 'KORKULUK': 2, 'DOSEME': 3, 'ODA': 3}
        self.temizle(context)
        if self.mod == 'OLCU':
            return {'FINISHED'} if self.olustu else {'CANCELLED'}
        if n < gerek[self.mod]:
            return {'CANCELLED'}
        try:
            uret(context, self.mod, self.noktalar, kapali)
        except Exception as e:
            self.report({'ERROR'}, "Oluşturulamadı: %s" % e)
            return {'CANCELLED'}
        return {'FINISHED'}

    def modal(self, context, event):
        if context.area:
            context.area.tag_redraw()
        if event.type in NAV or event.alt:
            return {'PASS_THROUGH'}
        region = context.region
        icinde = 0 <= event.mouse_region_x < region.width and 0 <= event.mouse_region_y < region.height
        if event.type == 'MOUSEMOVE':
            if icinde:
                self.guncelle(context, event)
            return {'PASS_THROUGH'}
        pres = event.value == 'PRESS'
        if event.type == 'LEFTMOUSE' and pres:
            if not icinde:
                return {'PASS_THROUGH'}
            self.guncelle(context, event)
            return self.nokta_ekle(context)
        if event.type in {'RET', 'NUMPAD_ENTER'} and pres:
            if self.yazi:
                return self.nokta_ekle(context)
            return self.bitir(context)
        if event.type == 'RIGHTMOUSE' and pres:
            return self.bitir(context)
        if event.type == 'ESC' and pres:
            self.temizle(context)
            return {'CANCELLED'}
        if event.type == 'BACK_SPACE' and pres:
            if self.yazi:
                self.yazi = self.yazi[:-1]
            elif self.noktalar:
                self.noktalar.pop()
            return {'RUNNING_MODAL'}
        if event.type == 'C' and pres and self.mod == 'DUVAR':
            return self.bitir(context, kapali=True)
        if event.type == 'O' and pres:
            self.ort = not self.ort
            return {'RUNNING_MODAL'}
        if event.type == 'G' and pres:
            m = context.scene.mimar
            m.izgara_acik = not m.izgara_acik
            return {'RUNNING_MODAL'}
        if pres and event.unicode and event.unicode in "0123456789.,":
            self.yazi += event.unicode
            return {'RUNNING_MODAL'}
        return {'PASS_THROUGH'}


# =====================================================================
#  PROJE / KAT OPERATÖRLERİ
# =====================================================================
class MIMAR_OT_proje_kur(Operator):
    bl_idname = "mimar.proje_kur"
    bl_label = "Projeyi Hazırla (metrik + plan görünümü)"
    bl_description = "Metrik birim, ilk kat, geniş görüş alanı ve plan görünümünü ayarlar"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        sc = context.scene
        us = sc.unit_settings
        us.system = 'METRIC'
        us.scale_length = 1.0
        us.length_unit = 'METERS'
        aktif_kat(context)
        kat_koleksiyonu(context)
        sp = context.space_data
        if sp and sp.type == 'VIEW_3D':
            sp.clip_end = 5000.0
            sp.clip_start = 0.05
        for ad in ("Cube",):
            o = bpy.data.objects.get(ad)
            if o and o.users_collection and len(bpy.data.objects) <= 3:
                bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.mimar.gorunum(tur='PLAN')
        self.report({'INFO'}, "Proje hazır: metrik birim, Zemin Kat oluşturuldu")
        return {'FINISHED'}


class MIMAR_UL_katlar(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        r = layout.row(align=True)
        r.prop(item, "name", text="", emboss=False, icon='COLLECTION_COLOR_04')
        r.label(text="%+.2f m" % item.kot)
        r.label(text="h=%.2f" % item.yukseklik)


class MIMAR_OT_kat_ekle(Operator):
    bl_idname = "mimar.kat_ekle"
    bl_label = "Kat ekle"
    bl_options = {'REGISTER', 'UNDO'}
    yon: EnumProperty(items=[("UST", "Üst", ""), ("ALT", "Bodrum", "")], default="UST")

    def execute(self, context):
        m = context.scene.mimar
        aktif_kat(context)
        h = m.kat_yuksekligi
        if self.yon == "UST":
            ust = max(m.katlar, key=lambda k: k.kot)
            kot = ust.kot + ust.yukseklik
            ad = "%d. Kat" % sum(1 for k in m.katlar if k.kot > -0.001)
        else:
            alt = min(m.katlar, key=lambda k: k.kot)
            kot = alt.kot - h
            ad = "Bodrum %d" % (sum(1 for k in m.katlar if k.kot < -0.001) + 1)
        k = m.katlar.add()
        k.name, k.kot, k.yukseklik = ad, kot, h
        m.kat_indeks = len(m.katlar) - 1
        kat_koleksiyonu(context, k)
        return {'FINISHED'}


class MIMAR_OT_kat_sil(Operator):
    bl_idname = "mimar.kat_sil"
    bl_label = "Katı ve içindekileri sil"
    bl_options = {'REGISTER', 'UNDO'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.label(text="Aktif katın tüm nesneleri silinecek. Emin misin?", icon='ERROR')

    def execute(self, context):
        m = context.scene.mimar
        if not m.katlar:
            return {'CANCELLED'}
        kat = aktif_kat(context)
        col = bpy.data.collections.get(kat.kol) if kat.kol else None
        if col:
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)
        m.katlar.remove(m.kat_indeks)
        m.kat_indeks = max(0, m.kat_indeks - 1)
        return {'FINISHED'}


class MIMAR_OT_kat_kopyala(Operator):
    bl_idname = "mimar.kat_kopyala"
    bl_label = "Katı kopyala (üste yeni kat)"
    bl_description = "Aktif katın tüm içeriğini kopyalayıp en üste yeni bir kat olarak ekler"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        kaynak = aktif_kat(context)
        ust = max(m.katlar, key=lambda k: k.kot)
        yeni = m.katlar.add()
        yeni.name = "%s (kopya)" % kaynak.name
        yeni.kot = ust.kot + ust.yukseklik
        yeni.yukseklik = kaynak.yukseklik
        yeni_idx = len(m.katlar) - 1
        kaynak_col = bpy.data.collections.get(kaynak.kol)
        yeni_col = kat_koleksiyonu(context, yeni)
        dz = yeni.kot - kaynak.kot
        esle = {}
        if kaynak_col:
            for o in kaynak_col.all_objects:
                c = o.copy()
                if o.data is not None:
                    c.data = o.data.copy()
                yeni_col.objects.link(c)
                esle[o] = c
            for o, c in esle.items():
                if o.parent in esle:
                    c.parent = esle[o.parent]
                    c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
                else:
                    c.location.z += dz
                for md in c.modifiers:
                    if getattr(md, "object", None) in esle:
                        md.object = esle[md.object]
                for anahtar in ("mimar_kesici", "mimar_donanim"):
                    if o.get(anahtar) in esle:
                        c[anahtar] = esle[o[anahtar]]
                c["mimar_kat"] = yeni.name
        m.kat_indeks = yeni_idx
        return {'FINISHED'}


class MIMAR_OT_kat_goster(Operator):
    bl_idname = "mimar.kat_goster"
    bl_label = "Kat görünürlüğü"
    bl_options = {'REGISTER', 'UNDO'}
    tur: EnumProperty(items=[("HEPSI", "Hepsi", ""), ("AKTIF", "Sadece aktif", ""), ("ALT", "Aktif ve altı", "")])

    def execute(self, context):
        m = context.scene.mimar
        akt = aktif_kat(context)
        for k in m.katlar:
            col = bpy.data.collections.get(k.kol) if k.kol else None
            if not col:
                continue
            if self.tur == "HEPSI":
                gizle = False
            elif self.tur == "AKTIF":
                gizle = (k.name != akt.name)
            else:
                gizle = k.kot > akt.kot + 0.001
            col.hide_viewport = gizle
        return {'FINISHED'}


# =====================================================================
#  ODA / DÖŞEME / KOLON / AKS OPERATÖRLERİ
# =====================================================================
class MIMAR_OT_oda_ekle(Operator):
    bl_idname = "mimar.oda_ekle"
    bl_label = "Dikdörtgen oda ekle"
    bl_description = "3D imleç konumundan başlayarak net en x boy ölçüsünde oda (zemin + etiket + duvar)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        c = context.scene.cursor.location
        g = m.izgara if m.izgara_acik else 0.0
        x = round(c.x / g) * g if g else c.x
        y = round(c.y / g) * g if g else c.y
        pts = [Vector((x, y, 0)), Vector((x + m.oda_en, y, 0)),
               Vector((x + m.oda_en, y + m.oda_boy, 0)), Vector((x, y + m.oda_boy, 0))]
        oda_poligon(context, pts, m.oda_ad, m.oda_tur, m.oda_duvar)
        # sonraki oda için imleci sağa kaydır
        t = m.duvar_kalinlik if m.oda_duvar else 0.0
        context.scene.cursor.location = (x + m.oda_en + t * 2, y, c.z)
        return {'FINISHED'}


class MIMAR_OT_otodoseme(Operator):
    bl_idname = "mimar.otodoseme"
    bl_label = "Otomatik döşeme (kat sınırı)"
    bl_description = "Aktif kattaki duvarların dış sınırına dikdörtgen döşeme koyar"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        kat = aktif_kat(context)
        objs = [o for o in kat_nesneleri(kat) if o.get("mimar_tip") in ("duvar", "kolon")]
        if not objs:
            self.report({'WARNING'}, "Bu katta duvar yok")
            return {'CANCELLED'}
        mn, mx = bbox_dunya(objs)
        pts = [Vector((mn.x, mn.y, 0)), Vector((mx.x, mn.y, 0)), Vector((mx.x, mx.y, 0)), Vector((mn.x, mx.y, 0))]
        doseme_poligon(context, pts)
        return {'FINISHED'}


class MIMAR_OT_kolon(Operator):
    bl_idname = "mimar.kolon"
    bl_label = "Kolon ekle (imleçte)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        c = context.scene.cursor.location
        kolon_olustur(context, Vector((c.x, c.y, 0)), m.kolon_boy, m.kolon_sekil)
        return {'FINISHED'}


class MIMAR_OT_aks(Operator):
    bl_idname = "mimar.aks"
    bl_label = "Aks sistemi oluştur"
    bl_description = "3D imleçten başlayarak aks çizgileri, aks balonları ve istenirse kolonlar"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        kat = aktif_kat(context)
        c = context.scene.cursor.location
        ox, oy, z = c.x, c.y, kat.kot + 0.01
        verts, edges = [], []

        def V(x, y):
            verts.append((x, y, 0.0))
            return len(verts) - 1

        toplam_x = (m.aks_nx - 1) * m.aks_ax
        toplam_y = (m.aks_ny - 1) * m.aks_ay
        ext = 1.5
        etiketler = []

        def balon(cx, cy, metin):
            r = 0.3
            ilk = None
            onc = None
            for k in range(25):
                a = 2 * pi * k / 24
                v = V(cx + cos(a) * r, cy + sin(a) * r)
                if onc is not None:
                    edges.append((onc, v))
                onc = v
            etiketler.append((cx, cy, metin))

        for i in range(m.aks_nx):
            x = i * m.aks_ax
            edges.append((V(x, -ext), V(x, toplam_y + ext)))
            balon(x, -ext - 0.3, str(i + 1))
        for j in range(m.aks_ny):
            y = j * m.aks_ay
            harf = chr(ord('A') + j % 26)
            edges.append((V(-ext, y), V(toplam_x + ext, y)))
            balon(-ext - 0.3, y, harf)
        obj = kenar_nesnesi(context, "Aks", verts, edges, "aks", loc=(ox, oy, z))
        for cx, cy, metin in etiketler:
            yazi_olustur(context, metin, (ox + cx, oy + cy, z), 0.3, ad="AksNo")
        if m.aks_kolon:
            for i in range(m.aks_nx):
                for j in range(m.aks_ny):
                    kolon_olustur(context, Vector((ox + i * m.aks_ax, oy + j * m.aks_ay, 0)),
                                  m.kolon_boy, m.kolon_sekil)
        return {'FINISHED'}


# =====================================================================
#  KAPI / PENCERE OPERATÖRLERİ
# =====================================================================
class MIMAR_OT_acilim(Operator):
    bl_idname = "mimar.acilim"
    bl_label = "Kapı / Pencere yerleştir"
    bl_description = "Duvarın üzerine tıkla; açıklık boolean ile oluşur. Sağ tık/Esc ile çık"
    bl_options = {'REGISTER', 'UNDO'}

    def invoke(self, context, event):
        if context.space_data is None or context.space_data.type != 'VIEW_3D':
            return {'CANCELLED'}
        context.window_manager.modal_handler_add(self)
        context.workspace.status_text_set("Duvara tıkla = yerleştir  |  Sağ tık / Esc = bitir")
        return {'RUNNING_MODAL'}

    def duvar_bul(self, context, event):
        region, rv3d = context.region, context.region_data
        co = (event.mouse_region_x, event.mouse_region_y)
        o = view3d_utils.region_2d_to_origin_3d(region, rv3d, co)
        d = view3d_utils.region_2d_to_vector_3d(region, rv3d, co)
        dg = context.evaluated_depsgraph_get()
        for _ in range(6):
            ok, loc, nor, idx, obj, mtx = context.scene.ray_cast(dg, o, d)
            if not ok:
                return None, None
            obj = getattr(obj, "original", obj)
            if obj.get("mimar_tip") == "duvar":
                return obj, loc
            o = loc + d * 0.002
        return None, None

    def modal(self, context, event):
        if event.type in NAV or event.alt:
            return {'PASS_THROUGH'}
        region = context.region
        icinde = 0 <= event.mouse_region_x < region.width and 0 <= event.mouse_region_y < region.height
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS' and icinde:
            duvar, loc = self.duvar_bul(context, event)
            if duvar is None:
                self.report({'INFO'}, "Duvar bulunamadı; bir duvara tıkla")
                return {'RUNNING_MODAL'}
            lp = duvar.matrix_world.inverted() @ loc
            if acilim_ekle(context, duvar, lp.x) is None:
                self.report({'WARNING'}, "Duvar bu açıklık için çok kısa")
            return {'RUNNING_MODAL'}
        if event.type in {'RIGHTMOUSE', 'ESC'} and event.value == 'PRESS':
            context.workspace.status_text_set(None)
            return {'FINISHED'}
        return {'PASS_THROUGH'}


class MIMAR_OT_acilim_sil(Operator):
    bl_idname = "mimar.acilim_sil"
    bl_label = "Seçili kapı/pencereyi sil"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        silinecek = set()
        for o in context.selected_objects:
            if o.get("mimar_tip") in ("kapi", "pencere", "kesici"):
                silinecek.add(o)
                for anahtar in ("mimar_kesici", "mimar_donanim"):
                    if o.get(anahtar):
                        silinecek.add(o[anahtar])
        if not silinecek:
            self.report({'WARNING'}, "Önce bir kapı/pencere seç")
            return {'CANCELLED'}
        for o in list(silinecek):
            if o.get("mimar_tip") == "kesici" and o.parent:
                for md in list(o.parent.modifiers):
                    if getattr(md, "object", None) == o:
                        o.parent.modifiers.remove(md)
        for o in silinecek:
            bpy.data.objects.remove(o, do_unlink=True)
        return {'FINISHED'}


class MIMAR_OT_duvar_guncelle(Operator):
    bl_idname = "mimar.duvar_guncelle"
    bl_label = "Seçili duvarları güncelle"
    bl_description = "Seçili duvarlara paneldeki kalınlık ve yüksekliği uygular (seçim yoksa aktif kattaki tüm duvarlar)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        walls = [o for o in context.selected_objects if o.get("mimar_tip") == "duvar"]
        if not walls:
            walls = [o for o in kat_nesneleri(aktif_kat(context)) if o.get("mimar_tip") == "duvar"]
        t, h = m.duvar_kalinlik, duvar_yuksekligi(context)
        for o in walls:
            duvar_mesh_yaz(o.data, o["mimar_uzunluk"], t, h, o.get("mimar_e0", 0.0), o.get("mimar_e1", 0.0))
            o["mimar_kalinlik"] = t
            o["mimar_yukseklik"] = h
            acilim_yenile(o)
        self.report({'INFO'}, "%d duvar güncellendi" % len(walls))
        return {'FINISHED'}


# =====================================================================
#  MERDİVEN
# =====================================================================
class MIMAR_OT_merdiven(Operator):
    bl_idname = "mimar.merdiven"
    bl_label = "Merdiven ekle (imleçte)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        kat = aktif_kat(context)
        H = kat.yukseklik
        n = max(3, int(round(H / m.mer_riht)))
        r = H / n
        g, w = m.mer_der, m.mer_gen
        a = n // 2 if m.mer_tur != "DUZ" else n
        bm = bmesh.new()
        if m.mer_tur == "DUZ":
            for i in range(n - 1):
                kutu(bm, i * g, 0, 0, (i + 1) * g, w, (i + 1) * r)
        else:
            for i in range(a - 1):
                kutu(bm, i * g, 0, 0, (i + 1) * g, w, (i + 1) * r)
            x0 = (a - 1) * g
            if m.mer_tur == "U":
                kutu(bm, x0, 0, 0, x0 + w, 2 * w + 0.1, a * r)
                for j in range(n - 1 - a):
                    kutu(bm, x0 - (j + 1) * g, w + 0.1, 0, x0 - j * g, 2 * w + 0.1, (a + 1 + j) * r)
            else:
                kutu(bm, x0, 0, 0, x0 + w, w, a * r)
                sag = (m.mer_tur == "L_SAG")
                for j in range(n - 1 - a):
                    z = (a + 1 + j) * r
                    if sag:
                        kutu(bm, x0, -(j + 1) * g, 0, x0 + w, -j * g, z)
                    else:
                        kutu(bm, x0, w + j * g, 0, x0 + w, w + (j + 1) * g, z)
        mesh = bpy.data.meshes.new("Merdiven")
        bm_mesh(bm, mesh)
        mesh_malzeme(mesh, ["Beton"])
        c = context.scene.cursor.location
        obj = nesne_ekle(context, "Merdiven", mesh, loc=(c.x, c.y, kat.kot), rot=radians(m.mer_aci), tip="merdiven")
        self.report({'INFO'}, "%d rıht, her biri %.1f cm" % (n, r * 100))
        return {'FINISHED'}


# =====================================================================
#  ÇATI, ZEMİN, AĞAÇ
# =====================================================================
class MIMAR_OT_cati(Operator):
    bl_idname = "mimar.cati"
    bl_label = "Çatı oluştur"
    bl_description = "Aktif katın duvarlarının üzerine çatı kurar"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        kat = aktif_kat(context)
        objs = [o for o in kat_nesneleri(kat) if o.get("mimar_tip") in ("duvar", "kolon", "doseme")]
        if not objs:
            self.report({'WARNING'}, "Bu katta duvar yok")
            return {'CANCELLED'}
        mn, mx = bbox_dunya(objs)
        e = m.cati_sacak
        x0, y0, x1, y1 = mn.x - e, mn.y - e, mx.x + e, mx.y + e
        z0 = kat.kot + kat.yukseklik
        W, D = x1 - x0, y1 - y0
        tg = math.tan(radians(m.cati_egim))
        bm = bmesh.new()
        onbellek = {}

        def V(x, y, z):
            anahtar = (round(x, 5), round(y, 5), round(z, 5))
            if anahtar not in onbellek:
                onbellek[anahtar] = bm.verts.new((x, y, z0 + z))
            return onbellek[anahtar]

        def yuz(pts, mat=0, yukari=True):
            vs = []
            for p in pts:
                v = V(*p)
                if v not in vs:
                    vs.append(v)
            if len(vs) < 3:
                return
            f = bm.faces.new(vs)
            f.material_index = mat
            if yukari:
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()

        tur = m.cati_tur
        duz = False
        if tur == "DUZ":
            duz = True
            kutu(bm, x0, y0, z0, x1, y1, z0 + m.cati_kalinlik, 2)
            p = 0.15
            ph = 0.6
            z1 = z0 + m.cati_kalinlik
            kutu(bm, x0, y0, z1, x1, y0 + p, z1 + ph, 1)
            kutu(bm, x0, y1 - p, z1, x1, y1, z1 + ph, 1)
            kutu(bm, x0, y0 + p, z1, x0 + p, y1 - p, z1 + ph, 1)
            kutu(bm, x1 - p, y0 + p, z1, x1, y1 - p, z1 + ph, 1)
        else:
            # yerel eksenler: a = sırt yönü (uzun kenar), b = sırta dik
            if W >= D:
                LA, LB = W, D

                def P(a, b, z):
                    return (x0 + a, y0 + b, z)
            else:
                LA, LB = D, W

                def P(a, b, z):
                    return (x0 + b, y0 + a, z)
            hb = LB / 2.0
            h = hb * tg
            if tur == "TEK":
                yuz([P(0, 0, 0), P(LA, 0, 0), P(LA, LB, LB * tg), P(0, LB, LB * tg)])
            elif tur == "BESIK":
                yuz([P(0, 0, 0), P(LA, 0, 0), P(LA, hb, h), P(0, hb, h)])
                yuz([P(LA, LB, 0), P(0, LB, 0), P(0, hb, h), P(LA, hb, h)])
                # alın duvarları (bina sınırı içinde, beşgen)
                ex = e * tg
                for a in (e, LA - e):
                    yuz([P(a, e, 0), P(a, LB - e, 0), P(a, LB - e, ex), P(a, hb, h), P(a, e, ex)], 1, False)
            else:  # KIRMA
                r0, r1 = hb, LA - hb
                if r1 - r0 < 0.01:
                    r0 = r1 = LA / 2.0
                yuz([P(0, 0, 0), P(LA, 0, 0), P(r1, hb, h), P(r0, hb, h)])
                yuz([P(LA, LB, 0), P(0, LB, 0), P(r0, hb, h), P(r1, hb, h)])
                yuz([P(0, LB, 0), P(0, 0, 0), P(r0, hb, h)])
                yuz([P(LA, 0, 0), P(LA, LB, 0), P(r1, hb, h)])
        mesh = bpy.data.meshes.new("Cati")
        if duz:
            bm_mesh(bm, mesh)
        else:
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
        mesh_malzeme(mesh, ["Cati_Kiremit", "Duvar_Siva", "Beton"])
        obj = nesne_ekle(context, "Cati", mesh, tip="cati")
        if not duz:
            md = obj.modifiers.new("Kalinlik", 'SOLIDIFY')
            md.thickness = m.cati_kalinlik
            md.offset = -1.0
        return {'FINISHED'}


class MIMAR_OT_zemin(Operator):
    bl_idname = "mimar.zemin"
    bl_label = "Arazi / çim zemin ekle"
    bl_options = {'REGISTER', 'UNDO'}
    boyut: FloatProperty(name="Kenar (m)", default=60.0, min=5.0, max=1000.0)

    def execute(self, context):
        kat = None
        mesh = bpy.data.meshes.new("Arazi")
        bm = bmesh.new()
        s = self.boyut / 2
        kutu(bm, -s, -s, -0.6, s, s, -0.25)
        bm_mesh(bm, mesh)
        mesh_malzeme(mesh, ["Cim"])
        obj = bpy.data.objects.new("Arazi", mesh)
        kok_koleksiyon(context.scene, "MIMAR_CEVRE").objects.link(obj)
        obj["mimar_tip"] = "arazi"
        return {'FINISHED'}


class MIMAR_OT_agac(Operator):
    bl_idname = "mimar.agac"
    bl_label = "Ağaç ekle (imleçte)"
    bl_options = {'REGISTER', 'UNDO'}
    boy: FloatProperty(name="Boy (m)", default=6.0, min=1.5, max=30.0)

    def execute(self, context):
        c = context.scene.cursor.location
        h = self.boy
        bm = bmesh.new()
        try:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.15, radius2=0.1, depth=h * 0.4)
        except TypeError:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, diameter1=0.3, diameter2=0.2, depth=h * 0.4)
        bmesh.ops.translate(bm, vec=(0, 0, h * 0.2), verts=bm.verts[:])
        for f in bm.faces:
            f.material_index = 0
        n0 = len(bm.faces)
        try:
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=h * 0.3)
        except TypeError:
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, diameter=h * 0.6)
        vs = res["verts"]
        bmesh.ops.translate(bm, vec=(0, 0, h * 0.7), verts=vs)
        for f in bm.faces[n0:]:
            f.material_index = 1
        mesh = bpy.data.meshes.new("Agac")
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh_malzeme(mesh, ["Gvde", "Yaprak"])
        obj = bpy.data.objects.new("Agac", mesh)
        obj.location = (c.x, c.y, c.z)
        kok_koleksiyon(context.scene, "MIMAR_CEVRE").objects.link(obj)
        obj["mimar_tip"] = "agac"
        return {'FINISHED'}


# =====================================================================
#  MOBİLYA
# =====================================================================
def _sandalye(cx, cy, yon):
    """yon=+1: +y'ye bakar (sırtlık -y tarafta)"""
    b = [(cx - .21, cy - .21, .43, cx + .21, cy + .21, .47, "Ahsap")]
    for dx in (-.19, .17):
        for dy in (-.19, .17):
            b.append((cx + dx, cy + dy, 0, cx + dx + .04, cy + dy + .04, .43, "Ahsap"))
    if yon > 0:
        b.append((cx - .21, cy - .21, .47, cx + .21, cy - .17, .9, "Ahsap"))
    else:
        b.append((cx - .21, cy + .17, .47, cx + .21, cy + .21, .9, "Ahsap"))
    return b


def _mob(tur):
    if tur == "YATAK_CIFT":
        w, d = 1.6, 2.0
        b = [(0, 0, 0, w, d, .28, "Ahsap"), (.03, .03, .28, w - .03, d - .03, .48, "Kumas_Beyaz"),
             (0, 0, .28, w, .07, 1.0, "Ahsap"), (.1, .15, .48, w / 2 - .05, .55, .56, "Kumas_Beyaz"),
             (w / 2 + .05, .15, .48, w - .1, .55, .56, "Kumas_Beyaz"),
             (.03, .9, .48, w - .03, d - .03, .52, "Kumas_Mavi")]
    elif tur == "YATAK_TEK":
        w, d = 0.9, 2.0
        b = [(0, 0, 0, w, d, .28, "Ahsap"), (.03, .03, .28, w - .03, d - .03, .48, "Kumas_Beyaz"),
             (0, 0, .28, w, .07, 1.0, "Ahsap"), (.15, .15, .48, w - .15, .55, .56, "Kumas_Beyaz"),
             (.03, .9, .48, w - .03, d - .03, .52, "Kumas_Mavi")]
    elif tur == "KOLTUK_3":
        w, d = 2.1, 0.9
        b = [(0, 0, 0, w, d, .4, "Kumas_Gri"), (0, 0, .4, w, .22, .85, "Kumas_Gri"),
             (0, .22, .4, .2, d, .65, "Kumas_Gri"), (w - .2, .22, .4, w, d, .65, "Kumas_Gri")]
    elif tur == "KOLTUK_TEK":
        w, d = 0.9, 0.9
        b = [(0, 0, 0, w, d, .4, "Kumas_Mavi"), (0, 0, .4, w, .22, .85, "Kumas_Mavi"),
             (0, .22, .4, .2, d, .65, "Kumas_Mavi"), (w - .2, .22, .4, w, d, .65, "Kumas_Mavi")]
    elif tur == "SEHPA":
        w, d = 1.0, 0.6
        b = [(0, 0, .38, w, d, .42, "Ahsap")]
        for x in (.03, w - .07):
            for y in (.03, d - .07):
                b.append((x, y, 0, x + .04, y + .04, .38, "Metal"))
    elif tur == "YEMEK":
        w, d = 1.6, 1.5
        b = [(0, .3, .72, w, 1.2, .76, "Ahsap")]
        for x in (.05, w - .09):
            for y in (.35, 1.11):
                b.append((x, y, 0, x + .04, y + .04, .72, "Ahsap"))
        for cx in (.4, 1.2):
            b += _sandalye(cx, .1, 1) + _sandalye(cx, 1.4, -1)
    elif tur == "CALISMA":
        w, d = 1.4, 1.2
        b = [(0, .4, .72, w, 1.1, .76, "Ahsap"), (0, .4, 0, .04, 1.1, .72, "Ahsap"),
             (w - .04, .4, 0, w, 1.1, .72, "Ahsap")] + _sandalye(w / 2, .2, 1)
    elif tur == "TV":
        w, d = 1.8, 0.4
        b = [(0, 0, 0, w, d, .45, "Ahsap"), (.35, .15, .45, w - .35, .2, 1.1, "Siyah")]
    elif tur == "GARDROP":
        w, d = 2.0, 0.6
        b = [(0, 0, 0, w, d, 2.2, "Ahsap"), (w / 2 - .01, d, .1, w / 2 + .01, d + .01, 2.1, "Siyah")]
    elif tur == "MUTFAK":
        w, d = 2.4, 0.6
        b = [(0, 0, 0, w, d, .85, "Ahsap"), (0, 0, .85, w, d, .89, "Granit"),
             (0, 0, 1.4, 1.2, .35, 2.1, "Ahsap")]
        for x in (1.4, 1.85):
            for y in (.12, .4):
                b.append((x, y - .08, .89, x + .3 - .05, y + .08, .9, "Siyah"))
    elif tur == "BUZDOLABI":
        w, d = 0.7, 0.7
        b = [(0, 0, 0, w, d, 1.8, "Metal"), (.02, d, 1.0, .05, d + .02, 1.6, "Siyah")]
    elif tur == "KUVET":
        w, d = 1.7, 0.75
        b = [(0, 0, 0, w, d, .55, "Seramik"), (.08, .08, .5, w - .08, d - .08, .52, "Cam")]
    elif tur == "DUS":
        w, d = 0.9, 0.9
        b = [(0, 0, 0, w, d, .1, "Seramik"), (0, 0, .1, w, .01, 2.0, "Cam"), (w - .01, 0, .1, w, d, 2.0, "Cam")]
    elif tur == "LAVABO":
        w, d = 0.6, 0.45
        b = [(0, 0, 0, w, d, .8, "Ahsap"), (0, 0, .8, w, d, .86, "Seramik")]
    elif tur == "KLOZET":
        w, d = 0.4, 0.7
        b = [(.03, .22, 0, w - .03, d, .4, "Seramik"), (.03, 0, 0, w - .03, .22, .8, "Seramik")]
    else:  # HALI
        w, d = 2.0, 3.0
        b = [(0, 0, 0, w, d, .012, "Kumas_Mavi")]
    return b, w, d


MOB_ITEMS = [
    ("YATAK_CIFT", "Çift kişilik yatak", ""), ("YATAK_TEK", "Tek kişilik yatak", ""),
    ("KOLTUK_3", "3'lü koltuk", ""), ("KOLTUK_TEK", "Tekli koltuk", ""), ("SEHPA", "Sehpa", ""),
    ("YEMEK", "Yemek masası + 4 sandalye", ""), ("CALISMA", "Çalışma masası", ""),
    ("TV", "TV ünitesi", ""), ("GARDROP", "Gardırop", ""), ("MUTFAK", "Mutfak tezgâhı", ""),
    ("BUZDOLABI", "Buzdolabı", ""), ("KUVET", "Küvet", ""), ("DUS", "Duş teknesi", ""),
    ("LAVABO", "Lavabo", ""), ("KLOZET", "Klozet", ""), ("HALI", "Halı", ""),
]


class MIMAR_OT_mobilya(Operator):
    bl_idname = "mimar.mobilya"
    bl_label = "Mobilya ekle"
    bl_options = {'REGISTER', 'UNDO'}
    tur: EnumProperty(items=MOB_ITEMS)

    def execute(self, context):
        m = context.scene.mimar
        kat = aktif_kat(context)
        kutular, w, d = _mob(self.tur)
        adlar = []
        for k in kutular:
            if k[6] not in adlar:
                adlar.append(k[6])
        bm = bmesh.new()
        for x0, y0, z0, x1, y1, z1, mat in kutular:
            kutu(bm, x0 - w / 2, y0 - d / 2, z0, x1 - w / 2, y1 - d / 2, z1, adlar.index(mat))
        mesh = bpy.data.meshes.new(self.tur.title())
        bm_mesh(bm, mesh)
        mesh_malzeme(mesh, adlar)
        c = context.scene.cursor.location
        nesne_ekle(context, self.tur.title(), mesh, loc=(c.x, c.y, kat.kot), rot=radians(m.mob_aci), tip="mobilya")
        return {'FINISHED'}


# =====================================================================
#  MALZEME, ÖLÇÜ, ALAN CETVELİ
# =====================================================================
class MIMAR_OT_malzeme_ata(Operator):
    bl_idname = "mimar.malzeme_ata"
    bl_label = "Malzeme ata"
    bl_options = {'REGISTER', 'UNDO'}
    ad: StringProperty()

    def execute(self, context):
        mat = malzeme(self.ad)
        sayi = 0
        for o in context.selected_objects:
            if o.type in {'MESH', 'CURVE', 'FONT'}:
                if len(o.data.materials) == 0:
                    o.data.materials.append(mat)
                else:
                    o.data.materials[0] = mat
                sayi += 1
        if not sayi:
            self.report({'WARNING'}, "Önce nesne seç")
            return {'CANCELLED'}
        return {'FINISHED'}


class MIMAR_OT_duvar_olcu(Operator):
    bl_idname = "mimar.duvar_olcu"
    bl_label = "Seçili duvarları ölçülendir"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        sayi = 0
        for o in context.selected_objects:
            if o.get("mimar_tip") == "duvar":
                L = o["mimar_uzunluk"]
                a = Vector((o.location.x, o.location.y, 0))
                ang = o.rotation_euler.z
                b = a + Vector((cos(ang), sin(ang), 0)) * L
                olcu_olustur(context, a, b)
                sayi += 1
        if not sayi:
            self.report({'WARNING'}, "Önce duvar seç")
            return {'CANCELLED'}
        return {'FINISHED'}


class MIMAR_OT_alan_cetveli(Operator):
    bl_idname = "mimar.alan_cetveli"
    bl_label = "Alan cetvelini çıkar"
    bl_description = "Tüm katlardaki odaların alan tablosunu 'Alan_Cetveli' metnine ve (kayıtlıysa) CSV dosyasına yazar"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        satirlar = [("Kat", "Oda", "Tür", "Net alan (m²)")]
        genel = 0.0
        ozet = []
        for k in m.katlar:
            top = 0.0
            for o in kat_nesneleri(k):
                if o.get("mimar_tip") == "oda":
                    a = o.get("mimar_alan", 0.0)
                    satirlar.append((k.name, o.get("mimar_ad", o.name),
                                     ODA_TURLERI.get(o.get("mimar_tur", "DIGER"), ("",))[0], "%.2f" % a))
                    top += a
            satirlar.append((k.name, "TOPLAM", "", "%.2f" % top))
            ozet.append("%s: %.2f m²" % (k.name, top))
            genel += top
        satirlar.append(("", "GENEL TOPLAM", "", "%.2f" % genel))
        txt = bpy.data.texts.get("Alan_Cetveli") or bpy.data.texts.new("Alan_Cetveli")
        txt.clear()
        txt.write("\n".join("%-16s %-22s %-16s %12s" % s for s in satirlar))
        if bpy.data.filepath:
            yol = os.path.join(os.path.dirname(bpy.data.filepath), "alan_cetveli.csv")
            try:
                with open(yol, "w", encoding="utf-8-sig", newline="") as f:
                    for s in satirlar:
                        f.write(";".join(s) + "\n")
            except Exception:
                pass
        self.report({'INFO'}, " | ".join(ozet) + " | Genel: %.2f m² (Text Editor > Alan_Cetveli)" % genel)
        return {'FINISHED'}


# =====================================================================
#  KAMERA, GÜNEŞ, RENDER, GÖRÜNÜM
# =====================================================================
def eski_sil(ad):
    o = bpy.data.objects.get(ad)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)


def ortho_olcek(W, H, sc):
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    oran = rx / float(ry)
    if oran >= 1:
        s = max(W, H * oran)
    else:
        s = max(H, W / oran)
    return s * 1.12


def kamera_yap(context, ad, loc, rot, ortho=None, lens=35.0, clip_s=0.05, clip_e=2000.0):
    eski_sil(ad)
    cam = bpy.data.cameras.new(ad)
    if ortho:
        cam.type = 'ORTHO'
        cam.ortho_scale = ortho
    cam.lens = lens
    cam.clip_start = clip_s
    cam.clip_end = clip_e
    o = bpy.data.objects.new(ad, cam)
    o.location = loc
    o.rotation_euler = rot
    kok_koleksiyon(context.scene, "MIMAR_KAMERALAR").objects.link(o)
    o["mimar_tip"] = "kamera"
    return o


def bina_bbox(context):
    objs = []
    for k in context.scene.mimar.katlar:
        objs += [o for o in kat_nesneleri(k) if o.get("mimar_tip") in
                 ("duvar", "kolon", "doseme", "cati", "merdiven")]
    if not objs:
        return None
    return bbox_dunya(objs)


class MIMAR_OT_kamera(Operator):
    bl_idname = "mimar.kamera"
    bl_label = "Kamera oluştur"
    bl_options = {'REGISTER', 'UNDO'}
    tur: EnumProperty(items=[("PLAN", "Plan", ""), ("CEPHE", "Cepheler", ""), ("KESIT", "Kesit", ""),
                             ("PERS", "Perspektif", ""), ("GOZ", "Göz hizası", "")])

    def execute(self, context):
        sc = context.scene
        m = sc.mimar
        kat = aktif_kat(context)
        bb = bina_bbox(context)
        yeni = None
        if self.tur == "PLAN":
            objs = [o for o in kat_nesneleri(kat) if o.get("mimar_tip") in ("duvar", "kolon", "doseme")]
            if not objs:
                self.report({'WARNING'}, "Bu katta duvar yok")
                return {'CANCELLED'}
            mn, mx = bbox_dunya(objs)
            c = (mn + mx) / 2
            W, H = mx.x - mn.x, mx.y - mn.y
            yeni = kamera_yap(context, "Plan_" + kat.name, (c.x, c.y, kat.kot + m.plan_kesit_h), (0, 0, 0),
                              ortho=ortho_olcek(W, H, sc), clip_s=0.01, clip_e=m.plan_kesit_h + 6.0)
        elif self.tur == "CEPHE":
            if not bb:
                self.report({'WARNING'}, "Önce bina çiz")
                return {'CANCELLED'}
            mn, mx = bb
            c = (mn + mx) / 2
            ekstra = 25.0
            Hz = mx.z - mn.z + 1.0
            sayfa = [("Cephe_On", (c.x, mn.y - ekstra, c.z), (pi / 2, 0, 0), mx.x - mn.x),
                     ("Cephe_Sag", (mx.x + ekstra, c.y, c.z), (pi / 2, 0, pi / 2), mx.y - mn.y),
                     ("Cephe_Arka", (c.x, mx.y + ekstra, c.z), (pi / 2, 0, pi), mx.x - mn.x),
                     ("Cephe_Sol", (mn.x - ekstra, c.y, c.z), (pi / 2, 0, -pi / 2), mx.y - mn.y)]
            for ad, loc, rot, genis in sayfa:
                yeni = kamera_yap(context, ad, loc, rot, ortho=ortho_olcek(genis, Hz, sc), clip_s=0.1, clip_e=200)
        elif self.tur == "KESIT":
            if not bb:
                self.report({'WARNING'}, "Önce bina çiz")
                return {'CANCELLED'}
            mn, mx = bb
            cur = sc.cursor.location
            zc = (mn.z + mx.z) / 2
            Hz = mx.z - mn.z + 1.0
            if m.kesit_yon == "Y":
                rotz = pi if m.kesit_ters else 0.0
                yeni = kamera_yap(context, "Kesit_AA", (cur.x, cur.y, zc), (pi / 2, 0, rotz),
                                  ortho=ortho_olcek(mx.x - mn.x, Hz, sc), clip_s=0.01, clip_e=300)
            else:
                rotz = -pi / 2 if m.kesit_ters else pi / 2
                yeni = kamera_yap(context, "Kesit_BB", (cur.x, cur.y, zc), (pi / 2, 0, rotz),
                                  ortho=ortho_olcek(mx.y - mn.y, Hz, sc), clip_s=0.01, clip_e=300)
        elif self.tur == "PERS":
            if not bb:
                self.report({'WARNING'}, "Önce bina çiz")
                return {'CANCELLED'}
            mn, mx = bb
            c = (mn + mx) / 2
            dist = (mx - mn).length * 1.15
            yon = Vector((-1.0, -1.2, 0.55)).normalized()
            loc = c + yon * dist
            rot = (c - loc).to_track_quat('-Z', 'Y').to_euler()
            yeni = kamera_yap(context, "Perspektif", loc, rot, lens=28.0, clip_e=3000)
        elif self.tur == "GOZ":
            cur = sc.cursor.location
            a = radians(m.goz_yon)
            # bakış: +Y yönünden a kadar saat yönünün tersine
            yeni = kamera_yap(context, "Goz_Hizasi", (cur.x, cur.y, kat.kot + 1.6),
                              (pi / 2, 0, a), lens=20.0, clip_s=0.05, clip_e=500)
        if yeni:
            sc.camera = yeni
        return {'FINISHED'}


class MIMAR_OT_gunes(Operator):
    bl_idname = "mimar.gunes"
    bl_label = "Güneş ve gökyüzü kur / güncelle"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        sc = context.scene
        m = sc.mimar
        ad = "Mimar_Gunes"
        obj = bpy.data.objects.get(ad)
        if obj is None:
            isik = bpy.data.lights.new(ad, 'SUN')
            obj = bpy.data.objects.new(ad, isik)
            kok_koleksiyon(sc, "MIMAR_CEVRE").objects.link(obj)
        az, el = radians(m.gunes_az), radians(m.gunes_yuk)
        s = Vector((sin(az) * cos(el), cos(az) * cos(el), sin(el)))
        obj.location = (0, 0, 40)
        obj.rotation_euler = s.to_track_quat('Z', 'Y').to_euler()
        obj.data.energy = m.gunes_guc
        obj.data.angle = radians(1.5)
        w = sc.world or bpy.data.worlds.new("Mimar_Gokyuzu")
        sc.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (m.gokyuzu[0], m.gokyuzu[1], m.gokyuzu[2], 1.0)
            bg.inputs["Strength"].default_value = 1.0
        return {'FINISHED'}


def cizgi_stili(context, ac):
    sc = context.scene
    sc.render.use_freestyle = ac
    vl = context.view_layer
    vl.use_freestyle = ac
    if ac:
        fs = vl.freestyle_settings
        ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Mimar")
        ls.select_silhouette = True
        ls.select_border = True
        ls.select_crease = True
        try:
            ls.linestyle.thickness = 1.6
            ls.linestyle.color = (0, 0, 0)
        except Exception:
            pass


class MIMAR_OT_render_ayar(Operator):
    bl_idname = "mimar.render_ayar"
    bl_label = "Render ayarlarını uygula"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        sc = context.scene
        m = sc.mimar
        if m.motor == "CYCLES":
            sc.render.engine = 'CYCLES'
            try:
                sc.cycles.samples = 96
                sc.cycles.use_denoising = True
            except Exception:
                pass
        else:
            for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
                try:
                    sc.render.engine = e
                    break
                except TypeError:
                    continue
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        sc.render.resolution_percentage = 100
        try:
            sc.view_settings.view_transform = 'Standard'
        except Exception:
            pass
        cizgi_stili(context, m.cizgili)
        return {'FINISHED'}


class MIMAR_OT_toplu_render(Operator):
    bl_idname = "mimar.toplu_render"
    bl_label = "Tüm kameraları render al"
    bl_description = "Sahnedeki tüm Mimar kameralarını sırayla render alıp klasöre kaydeder"

    def execute(self, context):
        sc = context.scene
        m = sc.mimar
        kameralar = [o for o in bpy.data.objects if o.get("mimar_tip") == "kamera"]
        if not kameralar:
            self.report({'WARNING'}, "Önce kamera oluştur")
            return {'CANCELLED'}
        klasor = bpy.path.abspath(m.render_dizin)
        if not bpy.data.filepath and m.render_dizin.startswith("//"):
            klasor = os.path.join(os.path.expanduser("~"), "MimarRender")
        os.makedirs(klasor, exist_ok=True)
        eski_kam, eski_yol = sc.camera, sc.render.filepath
        for k in kameralar:
            sc.camera = k
            sc.render.filepath = os.path.join(klasor, k.name)
            bpy.ops.render.render(write_still=True)
        sc.camera, sc.render.filepath = eski_kam, eski_yol
        self.report({'INFO'}, "%d görüntü kaydedildi: %s" % (len(kameralar), klasor))
        return {'FINISHED'}


class MIMAR_OT_gorunum(Operator):
    bl_idname = "mimar.gorunum"
    bl_label = "Görünüm"
    bl_options = {'REGISTER'}
    tur: EnumProperty(items=[("PLAN", "Plan", ""), ("PERS", "Perspektif", ""), ("XRAY", "Röntgen", ""),
                             ("TEL", "Tel kafes", "")])

    def execute(self, context):
        sp = context.space_data
        if sp is None or sp.type != 'VIEW_3D':
            return {'CANCELLED'}
        sh = sp.shading
        try:
            sh.show_xray = False
            if self.tur == "PLAN":
                bpy.ops.view3d.view_axis(type='TOP')
                sp.region_3d.view_perspective = 'ORTHO'
                sh.type = 'SOLID'
                sh.light = 'FLAT'
                sh.color_type = 'MATERIAL'
                sh.show_shadows = False
                sh.show_cavity = False
            elif self.tur == "PERS":
                sp.region_3d.view_perspective = 'PERSP'
                sh.type = 'SOLID'
                sh.light = 'STUDIO'
                sh.color_type = 'MATERIAL'
                sh.show_shadows = True
                sh.show_cavity = True
                sh.show_object_outline = True
            elif self.tur == "XRAY":
                sh.type = 'SOLID'
                sh.color_type = 'MATERIAL'
                sh.show_xray = True
                sh.xray_alpha = 0.45
            else:
                sh.type = 'WIREFRAME'
            sh.background_type = 'VIEWPORT'
            sh.background_color = (0.72, 0.82, 0.93)
        except Exception:
            pass
        return {'FINISHED'}


# =====================================================================
#  DXF ÇIKTISI
# =====================================================================
DXF_KATMANLAR = {"DUVAR": 7, "DOSEME": 8, "KOLON": 1, "KIRIS": 6, "KAPI": 3, "PENCERE": 5, "ODA": 2,
                 "MERDIVEN": 4, "MOBILYA": 30, "KORKULUK": 9, "OLCU": 2, "AKS": 1, "YAZI": 7}
DXF_TIPLER = {"duvar": "DUVAR", "doseme": "DOSEME", "kolon": "KOLON", "kiris": "KIRIS", "oda": "ODA",
              "merdiven": "MERDIVEN", "mobilya": "MOBILYA", "korkuluk": "KORKULUK"}


def dxf_metin(s):
    return "".join(c if ord(c) < 128 else "\\U+%04X" % ord(c) for c in s)


def alt_yuz_loopar(obj):
    me = obj.data
    if not hasattr(me, "polygons") or len(me.polygons) == 0:
        return []
    mw = obj.matrix_world
    m3 = mw.to_3x3()
    zmin = min((mw @ v.co).z for v in me.vertices)
    out = []
    for p in me.polygons:
        if (m3 @ p.normal).z < -0.9:
            pts = [mw @ me.vertices[i].co for i in p.vertices]
            if abs(sum(q.z for q in pts) / len(pts) - zmin) < 1e-3:
                out.append([(q.x, q.y) for q in pts])
    return out


def kat_cizim_ilkelleri(kat):
    """Bir katın 2B çizim ilkelleri: ('L',katman,a,b) ('T',katman,p,h,rot,metin) ('A',katman,c,r,a0,a1)"""
    il = []
    for o in kat_nesneleri(kat):
        tip = o.get("mimar_tip")
        if tip in DXF_TIPLER:
            for loop in alt_yuz_loopar(o):
                n = len(loop)
                for i in range(n):
                    il.append(('L', DXF_TIPLER[tip], loop[i], loop[(i + 1) % n]))
        elif tip in ("olcu", "aks"):
            mw = o.matrix_world
            for e in o.data.edges:
                a = mw @ o.data.vertices[e.vertices[0]].co
                b = mw @ o.data.vertices[e.vertices[1]].co
                il.append(('L', "OLCU" if tip == "olcu" else "AKS", (a.x, a.y), (b.x, b.y)))
        elif tip == "yazi":
            try:
                govde = o.data.body
                boyut = o.data.size
            except Exception:
                continue
            for i, satir in enumerate(govde.split("\n")):
                il.append(('T', "YAZI", (o.location.x, o.location.y - i * boyut * 1.4), boyut,
                           degrees(o.rotation_euler.z), satir))
        elif tip in ("kapi", "pencere"):
            mw = o.matrix_world
            w, t = o["mimar_w"], o["mimar_t"]

            def P(x, y):
                v = mw @ Vector((x, y, 0))
                return (v.x, v.y)

            katman = "KAPI" if tip == "kapi" else "PENCERE"
            k = [P(-w / 2, -t / 2), P(w / 2, -t / 2), P(w / 2, t / 2), P(-w / 2, t / 2)]
            for i in range(4):
                il.append(('L', katman, k[i], k[(i + 1) % 4]))
            if tip == "pencere":
                for yy in (-0.02, 0.0, 0.02):
                    il.append(('L', katman, P(-w / 2, yy), P(w / 2, yy)))
            else:
                mnt = bool(o.get("mimar_mentese", 0))
                sy = -1.0 if o.get("mimar_yon", 0) else 1.0
                hx = (w / 2 - FR) if mnt else (-w / 2 + FR)
                wl = w - 2 * FR
                il.append(('L', katman, P(hx, 0), P(hx, sy * wl)))
                base = 180.0 if mnt else 0.0
                acik = base + 90.0 * (-sy if mnt else sy)
                rotz = degrees(mw.to_euler().z)
                a0, a1 = sorted((base, acik))
                il.append(('A', katman, P(hx, 0), wl, (a0 + rotz) % 360.0, (a1 + rotz) % 360.0))
    return il


class MIMAR_OT_dxf(Operator, ExportHelper):
    bl_idname = "mimar.dxf"
    bl_label = "Planı DXF olarak dışa aktar"
    bl_description = "Duvar, kapı, pencere, kolon, oda, ölçü, aks ve yazıları AutoCAD DXF (2B plan) olarak yazar"
    filename_ext = ".dxf"
    filter_glob: StringProperty(default="*.dxf", options={'HIDDEN'})

    def execute(self, context):
        m = context.scene.mimar
        carpan = {"M": 1.0, "CM": 100.0, "MM": 1000.0}[m.dxf_birim]
        if m.dxf_kat == "AKTIF":
            katlar = [aktif_kat(context)]
        else:
            katlar = list(m.katlar)
        ilkel = []
        ofset = 0.0
        for k in katlar:
            il = kat_cizim_ilkelleri(k)
            xs = []
            for e in il:
                if e[0] == 'L':
                    xs += [e[2][0], e[3][0]]
                else:
                    xs.append(e[2][0])
            if not xs:
                continue
            mnx, mxx = min(xs), max(xs)
            dx = ofset - mnx
            for e in il:
                if e[0] == 'L':
                    ilkel.append(('L', e[1], (e[2][0] + dx, e[2][1]), (e[3][0] + dx, e[3][1])))
                elif e[0] == 'T':
                    ilkel.append(('T', e[1], (e[2][0] + dx, e[2][1]), e[3], e[4], e[5]))
                else:
                    ilkel.append(('A', e[1], (e[2][0] + dx, e[2][1]), e[3], e[4], e[5]))
            if m.dxf_kat == "HEPSI":
                ilkel.append(('T', "YAZI", (ofset, min(e[2][1] for e in il if e[0] == 'L') - 1.5 if any(e[0] == 'L' for e in il) else 0.0),
                              0.4, 0.0, k.name))
            ofset += (mxx - mnx) + 5.0
        if not ilkel:
            self.report({'WARNING'}, "Çıkarılacak çizim bulunamadı")
            return {'CANCELLED'}
        s = []
        w = s.append
        w("0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n0\nENDSEC")
        w("0\nSECTION\n2\nTABLES")
        w("0\nTABLE\n2\nLTYPE\n70\n1\n0\nLTYPE\n2\nCONTINUOUS\n70\n0\n3\nSolid line\n72\n65\n73\n0\n40\n0.0\n0\nENDTAB")
        w("0\nTABLE\n2\nLAYER\n70\n%d" % len(DXF_KATMANLAR))
        for ad, renk in DXF_KATMANLAR.items():
            w("0\nLAYER\n2\n%s\n70\n0\n62\n%d\n6\nCONTINUOUS" % (ad, renk))
        w("0\nENDTAB\n0\nENDSEC")
        w("0\nSECTION\n2\nENTITIES")
        for e in ilkel:
            if e[0] == 'L':
                (x1, y1), (x2, y2) = e[2], e[3]
                w("0\nLINE\n8\n%s\n10\n%.4f\n20\n%.4f\n30\n0.0\n11\n%.4f\n21\n%.4f\n31\n0.0"
                  % (e[1], x1 * carpan, y1 * carpan, x2 * carpan, y2 * carpan))
            elif e[0] == 'A':
                w("0\nARC\n8\n%s\n10\n%.4f\n20\n%.4f\n30\n0.0\n40\n%.4f\n50\n%.3f\n51\n%.3f"
                  % (e[1], e[2][0] * carpan, e[2][1] * carpan, e[3] * carpan, e[4], e[5]))
            else:
                w("0\nTEXT\n8\n%s\n10\n%.4f\n20\n%.4f\n30\n0.0\n40\n%.4f\n1\n%s\n50\n%.3f\n72\n1\n11\n%.4f\n21\n%.4f\n31\n0.0"
                  % (e[1], e[2][0] * carpan, e[2][1] * carpan, e[3] * carpan, dxf_metin(e[5]), e[4],
                     e[2][0] * carpan, e[2][1] * carpan))
        w("0\nENDSEC\n0\nEOF")
        with open(self.filepath, "w", encoding="ascii") as f:
            f.write("\n".join(s) + "\n")
        self.report({'INFO'}, "DXF yazıldı (%s). AutoCAD'de birim: %s" % (os.path.basename(self.filepath), m.dxf_birim))
        return {'FINISHED'}


# =====================================================================
#  ARAYÜZ (renkli paneller)
# =====================================================================
class MimarPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Mimar"


def _buton(layout, op, metin, ikon, **kw):
    o = layout.operator(op, text=metin, icon=ikon)
    for k, v in kw.items():
        setattr(o, k, v)
    return o


class MIMAR_PT_proje(MimarPanel, Panel):
    bl_label = "Proje & Katlar"
    bl_idname = "MIMAR_PT_proje"

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_01')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        r = l.row()
        r.scale_y = 1.5
        r.operator("mimar.proje_kur", icon='COLORSET_01_VEC')
        l.template_list("MIMAR_UL_katlar", "", m, "katlar", m, "kat_indeks", rows=4)
        r = l.row(align=True)
        _buton(r, "mimar.kat_ekle", "Üst kat", 'ADD', yon="UST")
        _buton(r, "mimar.kat_ekle", "Bodrum", 'TRIA_DOWN', yon="ALT")
        r = l.row(align=True)
        r.operator("mimar.kat_kopyala", text="Kopyala", icon='DUPLICATE')
        r2 = r.row(align=True)
        r2.alert = True
        r2.operator("mimar.kat_sil", text="Sil", icon='TRASH')
        r = l.row(align=True)
        _buton(r, "mimar.kat_goster", "Hepsi", 'HIDE_OFF', tur="HEPSI")
        _buton(r, "mimar.kat_goster", "Sadece bu", 'RESTRICT_SELECT_OFF', tur="AKTIF")
        _buton(r, "mimar.kat_goster", "Bu ve alt", 'TRIA_DOWN_BAR', tur="ALT")
        if 0 <= m.kat_indeks < len(m.katlar):
            k = m.katlar[m.kat_indeks]
            c = l.column(align=True)
            c.prop(k, "kot")
            c.prop(k, "yukseklik")
        c = l.column(align=True)
        c.prop(m, "kat_yuksekligi")
        c.prop(m, "plak")
        c.prop(m, "izgara_acik")
        if m.izgara_acik:
            c.prop(m, "izgara")
        c.prop(m, "ort_kilit")


class MIMAR_PT_cizim(MimarPanel, Panel):
    bl_label = "Çizim: Duvar, Oda, Döşeme"
    bl_idname = "MIMAR_PT_cizim"

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_02')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        b = l.box()
        b.label(text="Duvar", icon='COLORSET_02_VEC')
        c = b.column(align=True)
        c.prop(m, "duvar_kalinlik")
        c.prop(m, "duvar_yukseklik_oto")
        if not m.duvar_yukseklik_oto:
            c.prop(m, "duvar_yukseklik")
        c.prop(m, "duvar_mat", text="")
        r = b.row()
        r.scale_y = 1.5
        _buton(r, "mimar.ciz", "Duvar Çiz", 'GREASEPENCIL', mod="DUVAR")
        b.operator("mimar.duvar_guncelle", icon='FILE_REFRESH')
        b = l.box()
        b.label(text="Oda", icon='COLORSET_03_VEC')
        c = b.column(align=True)
        c.prop(m, "oda_tur", text="")
        c.prop(m, "oda_ad", text="")
        c.prop(m, "oda_duvar")
        r = b.row(align=True)
        r.scale_y = 1.4
        _buton(r, "mimar.ciz", "Köşeleri tıkla", 'MESH_DATA', mod="ODA")
        c = b.column(align=True)
        c.prop(m, "oda_en")
        c.prop(m, "oda_boy")
        b.operator("mimar.oda_ekle", icon='MESH_PLANE')
        b = l.box()
        b.label(text="Döşeme / Kiriş / Kolon", icon='COLORSET_04_VEC')
        r = b.row(align=True)
        _buton(r, "mimar.ciz", "Döşeme çiz", 'MESH_GRID', mod="DOSEME")
        r.operator("mimar.otodoseme", text="Otomatik", icon='AUTOMERGE_ON')
        c = b.column(align=True)
        c.prop(m, "kiris_gen")
        c.prop(m, "kiris_yuk")
        _buton(b, "mimar.ciz", "Kiriş çiz", 'MOD_SOLIDIFY', mod="KIRIS")
        r = b.row(align=True)
        r.prop(m, "kolon_sekil", text="")
        r.prop(m, "kolon_boy", text="")
        b.operator("mimar.kolon", icon='MESH_CUBE')
        b = l.box()
        b.label(text="Aks sistemi", icon='COLORSET_05_VEC')
        c = b.column(align=True)
        c.prop(m, "aks_nx")
        c.prop(m, "aks_ny")
        c.prop(m, "aks_ax")
        c.prop(m, "aks_ay")
        c.prop(m, "aks_kolon")
        b.operator("mimar.aks", icon='GRID')


class MIMAR_PT_acilim(MimarPanel, Panel):
    bl_label = "Kapı & Pencere"
    bl_idname = "MIMAR_PT_acilim"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_03')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        l.prop(m, "ac_tur", text="")
        c = l.column(align=True)
        c.prop(m, "ac_gen")
        c.prop(m, "ac_yuk")
        c.prop(m, "ac_den")
        if m.ac_tur in KAPI_TURLERI:
            c.prop(m, "ac_yon")
            c.prop(m, "ac_mentese")
        r = l.row()
        r.scale_y = 1.5
        r.operator("mimar.acilim", icon='COLORSET_03_VEC')
        r = l.row()
        r.alert = True
        r.operator("mimar.acilim_sil", icon='X')


class MIMAR_PT_yapi(MimarPanel, Panel):
    bl_label = "Merdiven, Çatı, Çevre"
    bl_idname = "MIMAR_PT_yapi"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_04')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        b = l.box()
        b.label(text="Merdiven (3D imleçte)", icon='COLORSET_04_VEC')
        c = b.column(align=True)
        c.prop(m, "mer_tur", text="")
        c.prop(m, "mer_gen")
        c.prop(m, "mer_riht")
        c.prop(m, "mer_der")
        c.prop(m, "mer_aci")
        b.operator("mimar.merdiven", icon='SORTSIZE')
        b = l.box()
        b.label(text="Çatı", icon='COLORSET_01_VEC')
        c = b.column(align=True)
        c.prop(m, "cati_tur", text="")
        if m.cati_tur not in ("DUZ",):
            c.prop(m, "cati_egim")
        c.prop(m, "cati_sacak")
        c.prop(m, "cati_kalinlik")
        b.operator("mimar.cati", icon='HOME')
        b = l.box()
        b.label(text="Çevre", icon='COLORSET_03_VEC')
        c = b.column(align=True)
        c.prop(m, "korkuluk_yuk")
        _buton(c, "mimar.ciz", "Korkuluk çiz", 'MOD_BUILD', mod="KORKULUK")
        c.operator("mimar.zemin", icon='MESH_PLANE')
        c.operator("mimar.agac", icon='OUTLINER_OB_FORCE_FIELD')


class MIMAR_PT_mobilya(MimarPanel, Panel):
    bl_label = "Mobilya & Donatı"
    bl_idname = "MIMAR_PT_mobilya"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_05')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        l.prop(m, "mob_aci")
        g = l.grid_flow(columns=2, align=True)
        ikon = {"YATAK": 'COLORSET_05_VEC', "KOLTUK": 'COLORSET_04_VEC', "KUVET": 'COLORSET_09_VEC',
                "DUS": 'COLORSET_09_VEC', "LAVABO": 'COLORSET_09_VEC', "KLOZET": 'COLORSET_09_VEC',
                "MUTFAK": 'COLORSET_02_VEC', "BUZDOLABI": 'COLORSET_13_VEC'}
        for kod, ad, _ in MOB_ITEMS:
            ic = 'COLORSET_03_VEC'
            for anahtar, v in ikon.items():
                if kod.startswith(anahtar):
                    ic = v
            _buton(g, "mimar.mobilya", ad, ic, tur=kod)


class MIMAR_PT_malzeme(MimarPanel, Panel):
    bl_label = "Malzemeler"
    bl_idname = "MIMAR_PT_malzeme"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_06')

    def draw(self, context):
        l = self.layout
        l.label(text="Seçili nesnelere uygula:")
        g = l.grid_flow(columns=2, align=True)
        for ad, metin, ikon in MALZEME_PANEL:
            _buton(g, "mimar.malzeme_ata", metin, ikon, ad=ad)


class MIMAR_PT_olcu(MimarPanel, Panel):
    bl_label = "Ölçü & Alan"
    bl_idname = "MIMAR_PT_olcu"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_07')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        c = l.column(align=True)
        c.prop(m, "olcu_ofset")
        c.prop(m, "yazi_boyut")
        _buton(l, "mimar.ciz", "Ölçü çiz (iki nokta)", 'DRIVER_DISTANCE', mod="OLCU")
        l.operator("mimar.duvar_olcu", icon='ARROW_LEFTRIGHT')
        l.operator("mimar.alan_cetveli", icon='TEXT')
        if m.katlar and 0 <= m.kat_indeks < len(m.katlar):
            kat = m.katlar[m.kat_indeks]
            nes = kat_nesneleri(kat)
            duvar = [o for o in nes if o.get("mimar_tip") == "duvar"]
            oda = [o for o in nes if o.get("mimar_tip") == "oda"]
            b = l.box()
            b.label(text="%s özeti" % kat.name, icon='INFO')
            b.label(text="Duvar: %d adet, %.1f m" % (len(duvar), sum(o.get("mimar_uzunluk", 0) for o in duvar)))
            b.label(text="Oda: %d adet, %.1f m² net" % (len(oda), sum(o.get("mimar_alan", 0) for o in oda)))


class MIMAR_PT_cikti(MimarPanel, Panel):
    bl_label = "Kamera, Render, DXF"
    bl_idname = "MIMAR_PT_cikti"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_08')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        b = l.box()
        b.label(text="Görünüm", icon='COLORSET_04_VEC')
        r = b.row(align=True)
        _buton(r, "mimar.gorunum", "Plan", 'COLORSET_03_VEC', tur="PLAN")
        _buton(r, "mimar.gorunum", "3B", 'COLORSET_04_VEC', tur="PERS")
        r = b.row(align=True)
        _buton(r, "mimar.gorunum", "Röntgen", 'COLORSET_05_VEC', tur="XRAY")
        _buton(r, "mimar.gorunum", "Tel", 'COLORSET_13_VEC', tur="TEL")
        b = l.box()
        b.label(text="Kameralar", icon='COLORSET_01_VEC')
        b.prop(m, "plan_kesit_h")
        _buton(b, "mimar.kamera", "Plan kamerası (aktif kat)", 'COLORSET_01_VEC', tur="PLAN")
        _buton(b, "mimar.kamera", "4 cephe kamerası", 'COLORSET_02_VEC', tur="CEPHE")
        b.prop(m, "kesit_yon", text="")
        b.prop(m, "kesit_ters")
        _buton(b, "mimar.kamera", "Kesit kamerası (3D imleçte)", 'COLORSET_03_VEC', tur="KESIT")
        _buton(b, "mimar.kamera", "Perspektif kamera", 'COLORSET_04_VEC', tur="PERS")
        b.prop(m, "goz_yon")
        _buton(b, "mimar.kamera", "Göz hizası (1.60 m, imleçte)", 'COLORSET_05_VEC', tur="GOZ")
        b = l.box()
        b.label(text="Işık & Render", icon='COLORSET_03_VEC')
        c = b.column(align=True)
        c.prop(m, "gunes_az")
        c.prop(m, "gunes_yuk")
        c.prop(m, "gunes_guc")
        c.prop(m, "gokyuzu")
        b.operator("mimar.gunes", icon='LIGHT_SUN')
        b.prop(m, "motor", text="")
        b.prop(m, "cizgili")
        b.operator("mimar.render_ayar", icon='SCENE')
        b.prop(m, "render_dizin", text="")
        r = b.row()
        r.scale_y = 1.4
        r.operator("mimar.toplu_render", icon='RENDER_STILL')
        b = l.box()
        b.label(text="CAD çıktısı", icon='COLORSET_13_VEC')
        b.prop(m, "dxf_birim", text="")
        b.prop(m, "dxf_kat", text="")
        b.operator("mimar.dxf", icon='EXPORT')


# =====================================================================
#  OTOMATİK EV (ALAN BAZLI)
# =====================================================================
EV_ILK_ALAN = {"SALON": 25.0, "YATAK": 14.0, "MUTFAK": 12.0, "BANYO": 5.0, "WC": 2.5, "BALKON": 8.0,
               "TERAS": 20.0, "GARAJ": 18.0, "KORIDOR": 10.0, "DEPO": 4.0, "OFIS": 10.0, "DIGER": 8.0}
DIS_MEKAN = ("BALKON", "TERAS")


def squarify(items, x, y, w, h):
    """items: [(idx, alan)] azalan sıralı, toplam = w*h. {idx: (x0,y0,x1,y1)}"""
    sonuc = {}

    def kotu(row, kenar):
        s = sum(a for _, a in row)
        mx = max(a for _, a in row)
        mn = min(a for _, a in row)
        return max(kenar * kenar * mx / (s * s), s * s / (kenar * kenar * mn))

    def yerlestir(row, x, y, w, h):
        s = sum(a for _, a in row)
        if w >= h:
            cw = s / h
            cy = y
            for i, a in row:
                ch = a / cw
                sonuc[i] = (x, cy, x + cw, cy + ch)
                cy += ch
            return x + cw, y, w - cw, h
        rh = s / w
        cx = x
        for i, a in row:
            cw2 = a / rh
            sonuc[i] = (cx, y, cx + cw2, y + rh)
            cx += cw2
        return x, y + rh, w, h - rh

    kalan = list(items)
    row = []
    while kalan:
        kenar = min(w, h)
        c = kalan[0]
        if not row or kotu(row + [c], kenar) <= kotu(row, kenar):
            row.append(c)
            kalan.pop(0)
        else:
            x, y, w, h = yerlestir(row, x, y, w, h)
            row = []
    if row:
        yerlestir(row, x, y, w, h)
    return sonuc


def _snap(v, g=0.05):
    return round(round(v, 6) / g) * g


def ev_plan_hesapla(m):
    uyari = []
    ic = [[b.tur, b.ad, b.alan] for b in m.ev_bolumler if b.tur not in DIS_MEKAN]
    dis = [(b.tur, b.ad, b.alan) for b in m.ev_bolumler if b.tur in DIS_MEKAN]
    if not ic:
        return None, ["En az bir iç mekân bölümü ekle"]
    A = m.ev_alan
    S = sum(b[2] for b in ic)
    if S < A - 3.0:
        ic.append(["KORIDOR", "Hol", A - S])
        uyari.append("Kalan %.1f m² 'Hol' olarak eklendi" % (A - S))
    elif S > A + 0.5:
        uyari.append("Bölümler toplamı %.1f m²; toplam alana sığması için orantılı küçültüldü" % S)
    W = max(3.0, _snap(math.sqrt(A * m.ev_oran)))
    D = max(3.0, _snap(A / W))
    sub = sum(b[2] for b in ic)
    k = (W * D) / sub
    for b in ic:
        b[2] *= k
    hub = 0
    bulundu = False
    for tur in ("KORIDOR", "SALON"):
        for i, b in enumerate(ic):
            if b[0] == tur and not bulundu:
                hub, bulundu = i, True
    if not bulundu:
        hub = max(range(len(ic)), key=lambda i: ic[i][2])
    sirali = sorted(range(len(ic)), key=lambda i: -ic[i][2])
    r = squarify([(i, ic[i][2]) for i in sirali], 0.0, 0.0, W, D)
    odalar = []
    for i, b in enumerate(ic):
        x0, y0, x1, y1 = [round(_snap(v), 4) for v in r[i]]
        if min(x1 - x0, y1 - y0) < 1.2:
            uyari.append("'%s' çok dar çıktı; alanları dengele" % b[1])
        odalar.append({"tur": b[0], "ad": b[1], "alan": b[2], "r": (x0, y0, x1, y1)})
    return {"oda": odalar, "dis": dis, "hub": hub, "W": W, "D": D}, uyari


def aralik_birlestir(liste):
    liste = sorted([sorted(x) for x in liste])
    out = []
    for a, b in liste:
        if out and a <= out[-1][1] + 1e-3:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def ortak_kenar(r1, r2):
    a, b, c, d = r1
    e, f, g, h = r2
    if abs(c - e) < 1e-3 or abs(a - g) < 1e-3:
        x = c if abs(c - e) < 1e-3 else a
        lo, hi = max(b, f), min(d, h)
        if hi - lo > 1e-3:
            return ('V', x, lo, hi)
    if abs(d - f) < 1e-3 or abs(b - h) < 1e-3:
        y = d if abs(d - f) < 1e-3 else b
        lo, hi = max(a, e), min(c, g)
        if hi - lo > 1e-3:
            return ('H', y, lo, hi)
    return None


def ev_ac_koy(context, duvarlar, yerlesik, o, c, lo, hi, tur, gen, yuk, den, poz=0.5):
    m = context.scene.mimar
    pay = 0.15
    if hi - lo < gen + 2 * pay:
        return False
    d = gen + 0.3
    merkez = lo + (hi - lo) * poz
    for ofs in (0.0, d, -d, 2 * d, -2 * d):
        p = merkez + ofs
        if p - gen / 2 < lo + pay or p + gen / 2 > hi - pay:
            continue
        if any(q[0] == o and abs(q[1] - c) < 1e-3 and abs(q[2] - p) < (q[3] + gen) / 2 + 0.1 for q in yerlesik):
            continue
        for w in duvarlar:
            if w["o"] == o and abs(w["c"] - c) < 1e-3 and w["a"] - 1e-3 <= p <= w["b"] + 1e-3:
                eski = (m.ac_tur, m.ac_gen, m.ac_yuk, m.ac_den, m.ac_yon, m.ac_mentese)
                m.ac_tur = tur
                m.ac_gen, m.ac_yuk, m.ac_den = gen, yuk, den
                m.ac_yon, m.ac_mentese = False, False
                try:
                    sonuc = acilim_ekle(context, w["obj"], p - w["a"])
                finally:
                    m.ac_tur = eski[0]
                    m.ac_gen, m.ac_yuk, m.ac_den = eski[1], eski[2], eski[3]
                    m.ac_yon, m.ac_mentese = eski[4], eski[5]
                if sonuc is not None:
                    yerlesik.append((o, c, p, gen))
                    return True
                return False
    return False


def ev_kat_uret(context, plan, ox, oy, katno, son_kat, bilgi):
    m = context.scene.mimar
    kat = aktif_kat(context)
    h = duvar_yuksekligi(context)
    td, ti = m.ev_dis_t, m.ev_ic_t
    W, D = plan["W"], plan["D"]
    xmin, ymin, xmax, ymax = ox, oy, ox + W, oy + D
    odalar = []
    for o in plan["oda"]:
        x0, y0, x1, y1 = o["r"]
        odalar.append(dict(o, r=(x0 + ox, y0 + oy, x1 + ox, y1 + oy)))
    hub = odalar[plan["hub"]]

    def dis_kenarlar(r):
        x0, y0, x1, y1 = r
        e = []
        if abs(y0 - ymin) < 1e-3:
            e.append(('H', y0, x0, x1, 'S'))
        if abs(y1 - ymax) < 1e-3:
            e.append(('H', y1, x0, x1, 'N'))
        if abs(x0 - xmin) < 1e-3:
            e.append(('V', x0, y0, y1, 'W'))
        if abs(x1 - xmax) < 1e-3:
            e.append(('V', x1, y0, y1, 'E'))
        return e

    # 1) oda zeminleri + etiketler (net ölçü)
    net_toplam = 0.0
    for o in odalar:
        x0, y0, x1, y1 = o["r"]
        a = (td if abs(x0 - xmin) < 1e-3 else ti) / 2
        b = (td if abs(x1 - xmax) < 1e-3 else ti) / 2
        c = (td if abs(y0 - ymin) < 1e-3 else ti) / 2
        d = (td if abs(y1 - ymax) < 1e-3 else ti) / 2
        pts = [Vector((x0 + a, y0 + c, 0)), Vector((x1 - b, y0 + c, 0)),
               Vector((x1 - b, y1 - d, 0)), Vector((x0 + a, y1 - d, 0))]
        ob = oda_poligon(context, pts, o["ad"], o["tur"], False)
        if ob:
            net_toplam += ob.get("mimar_alan", 0.0)
    # 2) kat döşemesi
    q = td / 2
    doseme_poligon(context, [Vector((xmin - q, ymin - q, 0)), Vector((xmax + q, ymin - q, 0)),
                             Vector((xmax + q, ymax + q, 0)), Vector((xmin - q, ymax + q, 0))])
    # 3) duvarlar
    H, V = {}, {}
    for o in odalar:
        x0, y0, x1, y1 = o["r"]
        for y in (y0, y1):
            H.setdefault(round(y, 3), []).append([x0, x1])
        for x in (x0, x1):
            V.setdefault(round(x, 3), []).append([y0, y1])
    duvarlar = []
    for c, lst in H.items():
        dis = abs(c - ymin) < 1e-3 or abs(c - ymax) < 1e-3
        for a, b in aralik_birlestir(lst):
            e = td / 2 if dis else 0.0
            ob = duvar_olustur(context, Vector((a, c, 0)), Vector((b, c, 0)), td if dis else ti, h, kat.kot,
                               e, e, ad="Duvar", tip="duvar")
            if ob:
                duvarlar.append({"obj": ob, "o": "H", "c": c, "a": a, "b": b})
    for c, lst in V.items():
        dis = abs(c - xmin) < 1e-3 or abs(c - xmax) < 1e-3
        for a, b in aralik_birlestir(lst):
            e = td / 2 if dis else 0.0
            ob = duvar_olustur(context, Vector((c, a, 0)), Vector((c, b, 0)), td if dis else ti, h, kat.kot,
                               e, e, ad="Duvar", tip="duvar")
            if ob:
                duvarlar.append({"obj": ob, "o": "V", "c": c, "a": a, "b": b})
    yerlesik = []
    # 4) iç kapılar: hol/salondan başlayarak tüm odaları bağla
    bagli = {plan["hub"]}
    while len(bagli) < len(odalar):
        en_iyi = None
        for i, o in enumerate(odalar):
            if i in bagli:
                continue
            for j in bagli:
                k = ortak_kenar(o["r"], odalar[j]["r"])
                if k and k[3] - k[2] >= 1.1 and (en_iyi is None or k[3] - k[2] > en_iyi[2][3] - en_iyi[2][2]):
                    en_iyi = (i, j, k)
        if en_iyi is None:
            break
        i, j, k = en_iyi
        bagli.add(i)
        islak = odalar[i]["tur"] in ("BANYO", "WC")
        ev_ac_koy(context, duvarlar, yerlesik, k[0], k[1], k[2], k[3], "KAPI", 0.8 if islak else 0.9, 2.1, 0.0)
    # 5) giriş kapısı (yalnız zemin kat)
    if katno == 0:
        sirali = [hub] + [o for o in odalar if o is not hub]
        yapildi = False
        for o in sirali:
            ek = [e for e in dis_kenarlar(o["r"]) if e[3] - e[2] >= 1.5]
            if not ek:
                continue
            ek.sort(key=lambda e: (e[4] != 'S', -(e[3] - e[2])))
            for e in ek:
                if ev_ac_koy(context, duvarlar, yerlesik, e[0], e[1], e[2], e[3], "GIRIS", 1.1, 2.2, 0.0, 0.35):
                    yapildi = True
                    break
            if yapildi:
                break
    # 6) pencereler / garaj kapısı
    for o in odalar:
        ek = sorted(dis_kenarlar(o["r"]), key=lambda e: -(e[3] - e[2]))
        if not ek or o["tur"] == "KORIDOR":
            continue
        if o["tur"] == "GARAJ":
            for e in ek:
                if ev_ac_koy(context, duvarlar, yerlesik, e[0], e[1], e[2], e[3], "GIRIS", 2.4, 2.2, 0.0):
                    break
            continue
        if o["tur"] in ("BANYO", "WC", "DEPO"):
            secenek = [("KUCUK", 0.6, 0.6, 1.5)]
        elif o["tur"] == "MUTFAK":
            secenek = [("PENCERE", 1.2, 1.2, 1.0), ("KUCUK", 0.6, 0.6, 1.5)]
        elif o["tur"] == "SALON":
            secenek = [("PENCERE", 1.8, 1.4, 0.8), ("PENCERE", 1.2, 1.3, 0.9)]
        else:
            secenek = [("PENCERE", 1.4, 1.3, 0.9), ("PENCERE", 1.0, 1.2, 1.0)]
        yapildi = False
        for e in ek:
            for tur, gen, yuk, den in secenek:
                if den + yuk <= h and ev_ac_koy(context, duvarlar, yerlesik, e[0], e[1], e[2], e[3], tur, gen, yuk, den):
                    yapildi = True
                    break
            if yapildi:
                break
    # 7) balkon / teras (ev dışına taşar)
    imlec_s = xmin + 0.3
    imlec_n = xmin + 0.3
    for tur, ad, alan in plan["dis"]:
        der = 1.5 if tur == "BALKON" else 3.0
        gen = alan / der
        yon = 'S'
        if imlec_s + gen > xmax:
            yon = 'N'
        if yon == 'S':
            x = imlec_s
            imlec_s += gen + 0.3
        else:
            x = imlec_n
            imlec_n += gen + 0.3
            if x + gen > xmax + 0.5:
                bilgi.append("'%s' sığmadı, atlandı" % ad)
                continue
        if yon == 'S':
            yo = ymin - td / 2
            pts = [Vector((x, yo - der, 0)), Vector((x + gen, yo - der, 0)), Vector((x + gen, yo, 0)), Vector((x, yo, 0))]
            ray = [Vector((x, yo, 0)), Vector((x, yo - der, 0)), Vector((x + gen, yo - der, 0)), Vector((x + gen, yo, 0))]
            kc = ymin
        else:
            yo = ymax + td / 2
            pts = [Vector((x, yo, 0)), Vector((x + gen, yo, 0)), Vector((x + gen, yo + der, 0)), Vector((x, yo + der, 0))]
            ray = [Vector((x, yo, 0)), Vector((x, yo + der, 0)), Vector((x + gen, yo + der, 0)), Vector((x + gen, yo, 0))]
            kc = ymax
        sl = doseme_poligon(context, pts, "BalkonDoseme")
        if sl:
            sl["mimar_tip"] = "balkon_doseme"
        oda_poligon(context, pts, ad, tur, False)
        korkuluk_olustur(context, ray)
        en = None
        for o in odalar:
            for e in dis_kenarlar(o["r"]):
                if e[0] == 'H' and abs(e[1] - kc) < 1e-3:
                    lo, hi = max(x, e[2]), min(x + gen, e[3])
                    if hi - lo > 0.9 and (en is None or hi - lo > en[1] - en[0]):
                        en = (lo, hi)
        if en:
            if not ev_ac_koy(context, duvarlar, yerlesik, 'H', kc, en[0], en[1], "BALKON", 1.6, 2.2, 0.0):
                ev_ac_koy(context, duvarlar, yerlesik, 'H', kc, en[0], en[1], "KAPI", 0.9, 2.1, 0.0)
    # 8) kat arası merdiven
    if m.ev_merdiven and not son_kat:
        x0, y0, x1, y1 = hub["r"]
        if x1 - x0 >= 3.8 and y1 - y0 >= 3.8:
            imlec = context.scene.cursor.location.copy()
            eski = (m.mer_tur, m.mer_aci)
            context.scene.cursor.location = (x0 + ti / 2 + 0.2, y0 + ti / 2 + 0.2, imlec.z)
            m.mer_tur, m.mer_aci = "L_SOL", 0.0
            try:
                bpy.ops.mimar.merdiven()
            finally:
                m.mer_tur, m.mer_aci = eski
                context.scene.cursor.location = imlec
        else:
            bilgi.append("Kat %d: hol/salon merdiven için küçük (en az 3.8 x 3.8 m), merdiven konmadı" % (katno + 1))
    bilgi.append("Kat %d: %d bölüm, net oda alanı %.1f m²" % (katno + 1, len(odalar), net_toplam))


class MIMAR_OT_ev_bolum(Operator):
    bl_idname = "mimar.ev_bolum"
    bl_label = "Bölüm işlemi"
    bl_options = {'REGISTER', 'UNDO'}
    islem: EnumProperty(items=[("EKLE", "Ekle", ""), ("SIL", "Sil", ""), ("TEMIZLE", "Temizle", ""),
                               ("ORNEK150", "150 m² örnek", ""), ("DAIRE3", "3+1 daire", "")])
    tur: StringProperty(default="SALON")

    def _ekle(self, m, tur, ad, alan):
        b = m.ev_bolumler.add()
        b.tur, b.ad, b.alan = tur, ad, alan

    def execute(self, context):
        m = context.scene.mimar
        if self.islem == "EKLE":
            n = sum(1 for b in m.ev_bolumler if b.tur == self.tur)
            ad = ODA_TURLERI[self.tur][0] + (" %d" % (n + 1) if n else "")
            self._ekle(m, self.tur, ad, EV_ILK_ALAN[self.tur])
            m.ev_indeks = len(m.ev_bolumler) - 1
        elif self.islem == "SIL":
            if 0 <= m.ev_indeks < len(m.ev_bolumler):
                m.ev_bolumler.remove(m.ev_indeks)
                m.ev_indeks = max(0, m.ev_indeks - 1)
        elif self.islem == "TEMIZLE":
            m.ev_bolumler.clear()
        elif self.islem == "ORNEK150":
            m.ev_bolumler.clear()
            for t, a, x in (("SALON", "Salon", 40), ("YATAK", "Yatak Odası 1", 30), ("YATAK", "Yatak Odası 2", 30),
                            ("YATAK", "Yatak Odası 3", 23), ("BANYO", "Banyo", 6), ("WC", "WC", 6),
                            ("MUTFAK", "Mutfak", 15)):
                self._ekle(m, t, a, x)
            m.ev_alan = 150.0
        elif self.islem == "DAIRE3":
            m.ev_bolumler.clear()
            for t, a, x in (("SALON", "Salon", 26), ("YATAK", "Yatak Odası 1", 15), ("YATAK", "Yatak Odası 2", 13),
                            ("YATAK", "Yatak Odası 3", 11), ("MUTFAK", "Mutfak", 11), ("BANYO", "Banyo", 5),
                            ("WC", "WC", 2.5), ("KORIDOR", "Hol", 16.5), ("BALKON", "Balkon", 8)):
                self._ekle(m, t, a, x)
            m.ev_alan = 100.0
        return {'FINISHED'}


class MIMAR_OT_ev_uret(Operator):
    bl_idname = "mimar.ev_uret"
    bl_label = "EVİ OLUŞTUR"
    bl_description = "Toplam alan ve bölümlerden duvar, kapı, pencere, döşeme, balkon, merdiven ve çatılı evi üretir (3D imleçten başlar)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        m = context.scene.mimar
        plan, uyari = ev_plan_hesapla(m)
        if plan is None:
            self.report({'WARNING'}, uyari[0])
            return {'CANCELLED'}
        aktif_kat(context)
        c = context.scene.cursor.location
        ox, oy = _snap(c.x), _snap(c.y)
        bilgi = list(uyari)
        for k in range(m.ev_kat):
            if k > 0:
                bpy.ops.mimar.kat_ekle(yon='UST')
            ev_kat_uret(context, plan, ox, oy, k, k == m.ev_kat - 1, bilgi)
        if m.ev_cati:
            bpy.ops.mimar.cati()
        self.report({'INFO'}, "Ev hazır (%.2f x %.2f m). " % (plan["W"], plan["D"]) + " | ".join(bilgi))
        return {'FINISHED'}


class MIMAR_UL_ev(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        r = layout.row(align=True)
        r.prop(item, "tur", text="")
        r.prop(item, "ad", text="")
        r.prop(item, "alan", text="")


class MIMAR_PT_ev(MimarPanel, Panel):
    bl_label = "Otomatik Ev (alan bazlı)"
    bl_idname = "MIMAR_PT_ev"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_01')

    def draw(self, context):
        l = self.layout
        m = context.scene.mimar
        r = l.row(align=True)
        _buton(r, "mimar.ev_bolum", "150 m² örnek", 'COLORSET_03_VEC', islem="ORNEK150")
        _buton(r, "mimar.ev_bolum", "3+1 daire", 'COLORSET_04_VEC', islem="DAIRE3")
        c = l.column(align=True)
        c.prop(m, "ev_alan")
        c.prop(m, "ev_oran")
        c.prop(m, "ev_kat")
        c.prop(m, "ev_dis_t")
        c.prop(m, "ev_ic_t")
        if m.ev_kat > 1:
            c.prop(m, "ev_merdiven")
        c.prop(m, "ev_cati")
        l.template_list("MIMAR_UL_ev", "", m, "ev_bolumler", m, "ev_indeks", rows=5)
        g = l.grid_flow(columns=3, align=True)
        for kod, (ad, _) in ODA_TURLERI.items():
            _buton(g, "mimar.ev_bolum", "+ " + ad.split(" ")[0], 'COLORSET_0%d_VEC' % (1 + list(ODA_TURLERI).index(kod) % 9),
                   islem="EKLE", tur=kod)
        r = l.row(align=True)
        _buton(r, "mimar.ev_bolum", "Seçiliyi sil", 'REMOVE', islem="SIL")
        r2 = r.row(align=True)
        r2.alert = True
        _buton(r2, "mimar.ev_bolum", "Temizle", 'TRASH', islem="TEMIZLE")
        ic = sum(b.alan for b in m.ev_bolumler if b.tur not in DIS_MEKAN)
        dis = sum(b.alan for b in m.ev_bolumler if b.tur in DIS_MEKAN)
        b = l.box()
        b.label(text="İç bölümler: %.1f / %.1f m²" % (ic, m.ev_alan), icon='INFO')
        if dis:
            b.label(text="Balkon/teras (dışarıda): %.1f m²" % dis)
        r = l.row()
        r.scale_y = 1.8
        r.operator("mimar.ev_uret", icon='COLORSET_01_VEC')


# =====================================================================
#  KAYIT
# =====================================================================
siniflar = (
    MimarKat, MimarEvBolum, MimarAyar,
    MIMAR_UL_katlar, MIMAR_UL_ev,
    MIMAR_OT_ciz, MIMAR_OT_proje_kur, MIMAR_OT_kat_ekle, MIMAR_OT_kat_sil, MIMAR_OT_kat_kopyala,
    MIMAR_OT_kat_goster, MIMAR_OT_oda_ekle, MIMAR_OT_otodoseme, MIMAR_OT_kolon, MIMAR_OT_aks,
    MIMAR_OT_acilim, MIMAR_OT_acilim_sil, MIMAR_OT_duvar_guncelle, MIMAR_OT_merdiven, MIMAR_OT_cati,
    MIMAR_OT_zemin, MIMAR_OT_agac, MIMAR_OT_mobilya, MIMAR_OT_malzeme_ata, MIMAR_OT_duvar_olcu,
    MIMAR_OT_alan_cetveli, MIMAR_OT_kamera, MIMAR_OT_gunes, MIMAR_OT_render_ayar,
    MIMAR_OT_toplu_render, MIMAR_OT_gorunum, MIMAR_OT_dxf, MIMAR_OT_ev_bolum, MIMAR_OT_ev_uret,
    MIMAR_PT_proje, MIMAR_PT_cizim, MIMAR_PT_ev, MIMAR_PT_acilim, MIMAR_PT_yapi, MIMAR_PT_mobilya,
    MIMAR_PT_malzeme, MIMAR_PT_olcu, MIMAR_PT_cikti,
)


def register():
    for c in siniflar:
        bpy.utils.register_class(c)
    bpy.types.Scene.mimar = PointerProperty(type=MimarAyar)


def unregister():
    del bpy.types.Scene.mimar
    for c in reversed(siniflar):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
