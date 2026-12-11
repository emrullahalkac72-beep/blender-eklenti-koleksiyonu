# -*- coding: utf-8 -*-
"""
CAD Precision - Blender 4.0+ için hassas CAD modelleme eklentisi
N-Panel > "CAD Precision" sekmesi

Kurulum: Blender > Edit > Preferences > Add-ons > Install... > bu dosyayı seç > etkinleştir.
"""

bl_info = {
    "name": "CAD Precision",
    "author": "Claude",
    "version": (1, 5, 0),
    "blender": (4, 0, 0),
    "location": "3D Görünüm > Kenar Çubuğu (N) > CAD Precision",
    "description": "Parametrik şekiller, fillet/chamfer, hassas delik/boolean, montaj ve ölçü HUD'u",
    "category": "3D View",
}

import math

import bpy
import bmesh
import blf
import gpu
from gpu_extras.batch import batch_for_shader
from bpy_extras import view3d_utils
from mathutils import Vector, Matrix, Euler, geometry
from bpy.props import (
    BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty,
)
from bpy.types import Operator, Panel, PropertyGroup

CUTTER_COLL = "CAD_Cutters"
PREVIEW = "CAD_Preview_Cutter"

# uzunluk birimi -> (metre başına birim sayısı, kısaltma)
UNIT_MAP = {
    'KILOMETERS': (1e-3, 'km'), 'METERS': (1.0, 'm'), 'CENTIMETERS': (1e2, 'cm'),
    'MILLIMETERS': (1e3, 'mm'), 'MICROMETERS': (1e6, 'µm'),
    'MILES': (1 / 1609.344, 'mi'), 'FEET': (1 / 0.3048, 'ft'),
    'INCHES': (1 / 0.0254, 'in'), 'THOU': (1 / 0.0000254, 'thou'),
}

# hızlı birim ön ayarları: anahtar -> (sistem, ölçek, uzunluk birimi, kısa ad)
UNIT_PRESETS = {
    'MM': ('METRIC', 0.001, 'MILLIMETERS', "mm"),
    'CM': ('METRIC', 0.01, 'CENTIMETERS', "cm"),
    'M': ('METRIC', 1.0, 'METERS', "m"),
    'IN': ('IMPERIAL', 0.0254, 'INCHES', "in"),
    'FT': ('IMPERIAL', 0.3048, 'FEET', "ft"),
}

# yüz anahtarı: (dış normal, normal ekseni, yüzey düzlemi eksenleri A,B)
FACES = {
    'PZ': ((0, 0, 1), 2, (0, 1)),
    'NZ': ((0, 0, -1), 2, (0, 1)),
    'PX': ((1, 0, 0), 0, (1, 2)),
    'NX': ((-1, 0, 0), 0, (1, 2)),
    'PY': ((0, 1, 0), 1, (0, 2)),
    'NY': ((0, -1, 0), 1, (0, 2)),
}


# --------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------
def fmt(context, v):
    """Blender birimindeki bir uzunluğu sahnenin birimiyle yazıya çevirir."""
    us = context.scene.unit_settings
    if us.system in {'METRIC', 'IMPERIAL'}:
        real = v * us.scale_length  # metre
        if us.length_unit in UNIT_MAP:
            f, s = UNIT_MAP[us.length_unit]
            return ("%.3f" % (real * f)).rstrip('0').rstrip('.') + " " + s
        return bpy.utils.units.to_string(us.system, 'LENGTH', real, precision=3)
    return ("%.3f" % v).rstrip('0').rstrip('.')


def current_unit_key(scene):
    """Sahne birimi bir ön ayara uyuyorsa anahtarını, yoksa None döndürür."""
    us = scene.unit_settings
    for key, (system, scale, unit, _name) in UNIT_PRESETS.items():
        if us.system == system and abs(us.scale_length - scale) < 1e-9 and us.length_unit == unit:
            return key
    return None


def unit_grid_step(scene):
    """Seçili uzunluk biriminin bir katına karşılık gelen Blender birimi."""
    us = scene.unit_settings
    if us.system in {'METRIC', 'IMPERIAL'} and us.length_unit in UNIT_MAP:
        factor, _suffix = UNIT_MAP[us.length_unit]
        scale = us.scale_length * factor
        if scale > 0:
            return 1.0 / scale
    return 1.0


def sync_grid_step(scene):
    """Otomatik ızgara açıksa adımı seçili sahne birimine eşitler."""
    p = getattr(scene, "cadp", None)
    if p is not None and getattr(p, "draw_grid_auto", True):
        step = unit_grid_step(scene)
        if abs(p.draw_step - step) > 1e-9:
            p.draw_step = step


def _grid_auto_update(self, context):
    if context and context.scene:
        sync_grid_step(context.scene)


def sync_units(scene):
    """Sahne birim ölçeği değiştiyse eklentideki uzunluk değerlerini fiziksel
    boyutları korunacak şekilde yeniden ölçekler; otomatik ızgara ise seçili birime uyar."""
    p = getattr(scene, "cadp", None)
    if p is None:
        return
    us = scene.unit_settings
    if us.system == 'NONE':
        return
    new = us.scale_length
    old = p.unit_ref
    if new <= 0 or abs(new - old) < 1e-12:
        return
    k = old / new
    p.unit_ref = new
    for prop in p.bl_rna.properties:
        if prop.type == 'FLOAT' and getattr(prop, "unit", 'NONE') == 'LENGTH':
            setattr(p, prop.identifier, getattr(p, prop.identifier) * k)
    sync_grid_step(scene)


def _unit_timer():
    try:
        for sc in bpy.data.scenes:
            sync_units(sc)
            # Uzunluk birimi (mm/cm/m) yalnızca gösterim olarak değişse bile ızgarayı güncelle.
            sync_grid_step(sc)
    except Exception:
        pass
    return 0.5


def world_bbox(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def local_bbox(obj):
    pts = [Vector(c) for c in obj.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def get_cutter_collection(context):
    coll = bpy.data.collections.get(CUTTER_COLL)
    if coll is None:
        coll = bpy.data.collections.new(CUTTER_COLL)
    if coll.name not in context.scene.collection.children:
        try:
            context.scene.collection.children.link(coll)
        except RuntimeError:
            pass
    return coll


def stash_cutter(context, ob):
    """Kesici nesneyi CAD_Cutters koleksiyonuna taşı, tel kafes yap."""
    coll = get_cutter_collection(context)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    ob.display_type = 'WIRE'
    ob.hide_render = True
    ob.select_set(False)


def to_object_mode(context):
    if context.object and context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')


def edit_bmesh(obj):
    if obj.mode == 'EDIT':
        return bmesh.from_edit_mesh(obj.data), True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    return bm, False


def commit_bmesh(obj, bm, in_edit):
    if in_edit:
        bmesh.update_edit_mesh(obj.data)
    else:
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


def ensure_scale_applied(context, obj):
    if any(abs(s - 1.0) > 1e-6 for s in obj.scale):
        with context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return True
    return False


def apply_boolean(context, target, cutter, operation, apply_now=True, solver='EXACT'):
    mod = target.modifiers.new("CAD_Boolean", 'BOOLEAN')
    mod.operation = operation
    mod.object = cutter
    mod.solver = solver
    if apply_now:
        if target.data.users > 1:
            target.data = target.data.copy()
        with context.temp_override(object=target, active_object=target, selected_objects=[target]):
            res = bpy.ops.object.modifier_apply(modifier=mod.name)
        if 'FINISHED' not in res:
            raise RuntimeError("Boolean uygulanamadı")


def cleanup_mesh(obj, dist, ngon, dissolve_deg):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=dist)
    if dissolve_deg > 0:
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(dissolve_deg),
                                 verts=bm.verts[:], edges=bm.edges[:])
    if ngon == 'QUADS':
        tris = [f for f in bm.faces if len(f.verts) == 3]
        if tris:
            bmesh.ops.join_triangles(bm, faces=tris,
                                     angle_face_threshold=math.radians(40),
                                     angle_shape_threshold=math.radians(40))
    elif ngon == 'TRIS':
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def profile_points(shape, w, l, r, sides, segs):
    if shape == 'RECT':
        hw, hl = w / 2, l / 2
        pts = [(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)]
    elif shape == 'SQUARE':
        hw = w / 2
        pts = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    elif shape == 'POLYGON':
        pts = [(r * math.cos(2 * math.pi * i / sides + math.pi / 2),
                r * math.sin(2 * math.pi * i / sides + math.pi / 2)) for i in range(sides)]
    elif shape == 'CIRCLE':
        pts = [(r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs))
               for i in range(segs)]
    else:  # ELLIPSE
        pts = [(w / 2 * math.cos(2 * math.pi * i / segs), l / 2 * math.sin(2 * math.pi * i / segs))
               for i in range(segs)]
    # sınır kutusunun merkezine al
    minx = min(p[0] for p in pts); maxx = max(p[0] for p in pts)
    miny = min(p[1] for p in pts); maxy = max(p[1] for p in pts)
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    pts = [(x - cx, y - cy) for x, y in pts]
    return pts, (maxx - minx), (maxy - miny)


def prism_bmesh(pts, height, z0=0.0):
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z0)) for x, y in pts]
    face = bm.faces.new(verts)
    if height > 0:
        res = bmesh.ops.extrude_face_region(bm, geom=[face])
        vs = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(0, 0, height), verts=vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


MAX_ARRAY = 5000


def array_count(p):
    m = p.arr_mode
    if m == 'GRID':
        return p.arr_count_x * p.arr_count_y * p.arr_count_z
    if m == 'LINEAR':
        return p.arr_lin_count
    if m == 'CIRCULAR':
        return p.arr_circ_count
    return 1


def grid_offsets(p, size):
    """GRID / LINEAR için dünya eksenlerinde ofset listesi. size = (x, y, z) nesne ölçüsü."""
    def step(ax, gap):
        return gap if p.arr_pitch else size[ax] + gap

    if p.arr_mode == 'LINEAR':
        ax = 'XYZ'.index(p.arr_lin_axis)
        counts = [1, 1, 1]
        steps = [0.0, 0.0, 0.0]
        counts[ax] = p.arr_lin_count
        steps[ax] = step(ax, p.arr_lin_gap)
    else:
        counts = [p.arr_count_x, p.arr_count_y, p.arr_count_z]
        steps = [step(0, p.arr_gap_x), step(1, p.arr_gap_y), step(2, p.arr_gap_z)]
    shift = Vector([(counts[i] - 1) * steps[i] / 2 if p.arr_center else 0.0 for i in range(3)])
    return [Vector((i * steps[0], j * steps[1], k * steps[2])) - shift
            for k in range(counts[2]) for j in range(counts[1]) for i in range(counts[0])]


def circular_items(p):
    """Çember merkezine göre (konum ofseti, Euler dönüş) listesi."""
    n = p.arr_circ_count
    span = p.arr_circ_angle
    full = span >= math.radians(359.99)
    R = p.arr_circ_radius
    out = []
    for i in range(n):
        if n == 1:
            t = p.arr_circ_start
        elif full:
            t = p.arr_circ_start + span * i / n
        else:
            t = p.arr_circ_start + span * i / (n - 1)
        c, s = math.cos(t), math.sin(t)
        if p.arr_circ_axis == 'Z':
            off, eul = Vector((R * c, R * s, 0)), Euler((0, 0, t))
        elif p.arr_circ_axis == 'X':
            off, eul = Vector((0, R * c, R * s)), Euler((t, 0, 0))
        else:
            off, eul = Vector((R * c, 0, R * s)), Euler((0, -t, 0))
        if not p.arr_circ_rotate:
            eul = Euler((0, 0, 0))
        out.append((off, eul))
    return out


# --------------------------------------------------------------------------
# Özellikler
# --------------------------------------------------------------------------
# --- SKETCH-BEGIN ---
PLANE_AXES = {
    'XY': ((1, 0, 0), (0, 1, 0)),
    'XZ': ((1, 0, 0), (0, 0, 1)),
    'YZ': ((0, 1, 0), (0, 0, 1)),
}
ANGLE_SNAP = {'FREE': 0, 'A15': 15, 'A45': 45, 'A90': 90}
ANGLE_ORDER = ['FREE', 'A15', 'A45', 'A90']


def plane_axes(plane):
    # çizim düzleminin birim eksenleri (u, v) ve normali
    u, v = (Vector(a) for a in PLANE_AXES[plane])
    return u, v, u.cross(v)


def _clean(vec):
    return Vector([0.0 if abs(c) < 1e-9 else c for c in vec])


def apply_snaps(raw, last, u, v, origin, ang_step, grid):
    # raw: düzlem üzerindeki ham fare noktası; ang_step radyan (0 = kapalı); grid adım (0 = kapalı)
    q = raw
    if last is not None and ang_step > 0:
        d = q - last
        L = d.length
        if L > 1e-12:
            a = round(math.atan2(d.dot(v), d.dot(u)) / ang_step) * ang_step
            if grid > 0:
                L = round(L / grid) * grid
            q = last + L * (math.cos(a) * u + math.sin(a) * v)
    elif grid > 0:
        rel = q - origin
        x = round(rel.dot(u) / grid) * grid
        y = round(rel.dot(v) / grid) * grid
        q = origin + x * u + y * v
    return _clean(q)


def dir_point(last, toward, L, u):
    # son noktadan 'toward' yönünde L uzaklıktaki nokta
    d = toward - last
    if d.length < 1e-12:
        d = u
    return _clean(last + d * (L / d.length))


def poly_area(pts2d):
    a = 0.0
    n = len(pts2d)
    for i in range(n):
        x1, y1 = pts2d[i]
        x2, y2 = pts2d[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return a / 2.0


def poly_self_intersects(pts2d):
    n = len(pts2d)

    def ccw(a, b, c):
        return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])

    for i in range(n):
        a, b = pts2d[i], pts2d[(i + 1) % n]
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue  # komşu kenarlar
            c, d = pts2d[j], pts2d[(j + 1) % n]
            if ccw(a, b, c) * ccw(a, b, d) < 0 and ccw(c, d, a) * ccw(c, d, b) < 0:
                return True
    return False


def sketch_kind(n, closed):
    if n == 0:
        return 'NONE'
    if n == 1:
        return 'VERTEX'
    if n == 2:
        return 'EDGE'
    return 'FACE' if closed else 'POLY'


def sketch_metrics(pts, closed, u, v):
    # (toplam uzunluk veya çevre, alan)
    n = len(pts)
    total = sum((pts[i + 1] - pts[i]).length for i in range(n - 1))
    area = 0.0
    if closed and n >= 3:
        total += (pts[0] - pts[-1]).length
        area = abs(poly_area([(q.dot(u), q.dot(v)) for q in pts]))
    return total, area


class _Sketch:
    def __init__(self):
        self.active = False
        self.reset()

    def reset(self):
        self.pts = []
        self.cur = None
        self.typed = ""
        self.closed = False
        self.near_first = False
        self.plane = 'XY'
        self.origin = Vector((0, 0, 0))


SK = _Sketch()
# --- SKETCH-END ---


def fmt_area(context, a):
    us = context.scene.unit_settings
    if us.system in {'METRIC', 'IMPERIAL'} and us.length_unit in UNIT_MAP:
        f, s = UNIT_MAP[us.length_unit]
        k = us.scale_length * f
        txt = ("%.3f" % (a * k * k)).rstrip('0').rstrip('.') + " " + s + "²"
        if us.system == 'METRIC' and us.length_unit != 'METERS':
            m2 = a * us.scale_length ** 2
            txt += "  (%s m²)" % ("%.3f" % m2).rstrip('0').rstrip('.')
        return txt
    return ("%.3f" % a).rstrip('0').rstrip('.')


def unit_to_bu(context, x):
    # sahnenin gösterim biriminde yazılan değeri Blender birimine çevirir
    us = context.scene.unit_settings
    if us.system in {'METRIC', 'IMPERIAL'} and us.length_unit in UNIT_MAP:
        f, _s = UNIT_MAP[us.length_unit]
        k = us.scale_length * f
        if k > 0:
            return x / k
    return x


def align_view_to_plane(rv3d, plane, origin):
    """3D görünümü seçilen çizim düzlemine dik, ortografik görünüme alır."""
    view_normals = {
        'XY': Vector((0.0, 0.0, 1.0)),   # Üst görünüş
        'XZ': Vector((0.0, -1.0, 0.0)),  # Ön görünüş
        'YZ': Vector((1.0, 0.0, 0.0)),   # Sağ görünüş
    }
    # Dikey düzlemlerde Z yukarı; XY düzleminde Y yukarı kalır.
    up = Vector((0.0, 1.0, 0.0)) if plane == 'XY' else Vector((0.0, 0.0, 1.0))
    rv3d.view_rotation = view_normals[plane].to_track_quat('Z', 'Y')
    rv3d.view_perspective = 'ORTHO'
    rv3d.view_location = origin


def mouse_to_plane(region, rv3d, coord, origin, normal):
    ro = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)
    rd = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)
    hit = geometry.intersect_line_plane(ro, ro + rd, origin, normal)
    if hit is None or (hit - ro).dot(rd) < 0:
        return None
    return hit


def _hole_update(self, context):
    if not self.live_preview:
        return
    pv = bpy.data.objects.get(PREVIEW)
    if not pv:
        return
    tgt = bpy.data.objects.get(pv.get("cadp_target", ""))
    if tgt:
        try:
            make_cutter(context, tgt, PREVIEW, existing=pv)
        except Exception:
            pass


def _dist(name, desc, default, mn=1e-6, update=None):
    kw = {"update": update} if update else {}
    return FloatProperty(name=name, description=desc, default=default, min=mn,
                         soft_max=100000.0, unit='LENGTH', subtype='DISTANCE', **kw)


class CADP_Props(PropertyGroup):
    # değerlerin hangi sahne ölçeğine göre tutulduğu (dahili; varsayılanlar mm'dir)
    unit_ref: FloatProperty(name="Birim referansı", default=0.001, precision=6,
                            description="Dahili: ölçülerin kaydedildiği sahne birim ölçeği")

    # --- temel şekil ---
    shape_type: EnumProperty(
        name="Şekil", default='RECT',
        items=[('RECT', "Dikdörtgen", "Genişlik x Uzunluk", 'MESH_PLANE', 0),
               ('SQUARE', "Kare", "Eşit kenarlı", 'MESH_GRID', 1),
               ('POLYGON', "Çokgen", "N kenarlı çokgen", 'MESH_CONE', 2),
               ('CIRCLE', "Daire", "Yarıçap ile daire", 'MESH_CIRCLE', 3),
               ('ELLIPSE', "Elips", "Genişlik x Uzunluk elips", 'MESH_UVSPHERE', 4)])
    width: _dist("Genişlik (X)", "X yönündeki ölçü", 100.0)
    length: _dist("Uzunluk (Y)", "Y yönündeki ölçü", 60.0)
    radius: _dist("Yarıçap", "Daire / çokgen yarıçapı", 30.0)
    sides: IntProperty(name="Kenar Sayısı", default=6, min=3, max=128)
    segments: IntProperty(name="Segment", description="Daire/elips çözünürlüğü",
                          default=48, min=8, max=256)
    thickness: FloatProperty(name="Kalınlık / Yükseklik", description="Ekstrüzyon yüksekliği (0 = düz 2D profil)",
                             default=10.0, min=0.0, soft_max=100000.0, unit='LENGTH', subtype='DISTANCE')
    align: EnumProperty(
        name="Hizalama", default='CENTER',
        items=[('CENTER', "Merkez", "Şekil referans noktasında ortalanır"),
               ('BOTTOM_LEFT', "Sol-Alt", "Şeklin sol-alt köşesi referansa oturur"),
               ('TOP_RIGHT', "Sağ-Üst", "Şeklin sağ-üst köşesi referansa oturur")])
    align_to: EnumProperty(
        name="Referans", default='CURSOR',
        items=[('CURSOR', "3D İmleç", ""), ('ACTIVE', "Aktif Nesne", "")])

    # --- çoğaltma / dizi ---
    arr_mode: EnumProperty(
        name="Dizi Türü", default='NONE',
        items=[('NONE', "Tek", "Tek nesne oluştur", 'X', 0),
               ('GRID', "Izgara", "X/Y/Z yönünde ızgara düzeni", 'GRID', 1),
               ('LINEAR', "Doğrusal", "Tek eksen boyunca sıralı dizilim", 'MOD_ARRAY', 2),
               ('CIRCULAR', "Çember", "Çember üzerinde eşit dağılım", 'MESH_TORUS', 3)])
    arr_count_x: IntProperty(name="Adet X", default=3, min=1, max=200)
    arr_count_y: IntProperty(name="Adet Y", default=3, min=1, max=200)
    arr_count_z: IntProperty(name="Adet Z", default=1, min=1, max=200)
    arr_gap_x: FloatProperty(name="Boşluk X", default=10.0, unit='LENGTH', subtype='DISTANCE')
    arr_gap_y: FloatProperty(name="Boşluk Y", default=10.0, unit='LENGTH', subtype='DISTANCE')
    arr_gap_z: FloatProperty(name="Boşluk Z", default=10.0, unit='LENGTH', subtype='DISTANCE')
    arr_pitch: BoolProperty(
        name="Merkezden merkeze mesafe", default=False,
        description="Açıksa değer nesneler arası boşluk değil, merkezden merkeze mesafe olur")
    arr_center: BoolProperty(
        name="Diziyi ortala", default=False,
        description="Dizi, ilk nesne yerine referans noktası etrafında ortalanır")
    arr_lin_axis: EnumProperty(
        name="Eksen", default='X',
        items=[('X', "X", ""), ('Y', "Y", ""), ('Z', "Z", "")])
    arr_lin_count: IntProperty(name="Adet", default=5, min=1, max=1000)
    arr_lin_gap: FloatProperty(name="Boşluk", default=10.0, unit='LENGTH', subtype='DISTANCE')
    arr_circ_count: IntProperty(name="Adet", default=6, min=1, max=1000)
    arr_circ_radius: _dist("Çember yarıçapı", "Nesne merkezlerinin dizildiği çemberin yarıçapı", 100.0)
    arr_circ_angle: FloatProperty(
        name="Toplam açı", default=math.radians(360), min=math.radians(1),
        max=math.radians(360), subtype='ANGLE',
        description="360° tam çember; daha küçükse yay üzerinde (uçlar dahil) dağıtılır")
    arr_circ_start: FloatProperty(name="Başlangıç açısı", default=0.0, subtype='ANGLE')
    arr_circ_axis: EnumProperty(
        name="Düzlem", default='Z',
        items=[('Z', "Z ekseni (yatay)", "XY düzleminde çember"),
               ('X', "X ekseni", "YZ düzleminde çember"),
               ('Y', "Y ekseni", "XZ düzleminde çember")])
    arr_circ_rotate: BoolProperty(
        name="Merkeze dön", default=True,
        description="Her kopya çember merkezine göre döndürülür")
    arr_linked: BoolProperty(
        name="Bağlantılı kopyalar", default=False,
        description="Açıksa tüm kopyalar aynı mesh verisini paylaşır (birini düzenleyince hepsi değişir)")
    arr_group: BoolProperty(
        name="Koleksiyonda topla", default=True,
        description="Kopyalar 'Dizi_...' adlı yeni bir koleksiyona konur")

    # --- serbest çizim ---
    draw_plane: EnumProperty(
        name="Düzlem", default='XY',
        items=[('XY', "XY", "Plan: yatay düzlemde çiz (3D imlecin yüksekliğinde)"),
               ('XZ', "XZ", "Ön görünüş düzleminde çiz"),
               ('YZ', "YZ", "Yan görünüş düzleminde çiz")])
    draw_grid: BoolProperty(
        name="Izgaraya yakala", default=False,
        description="Tıklanan noktalar ızgara adımının katlarına yuvarlanır")
    draw_grid_auto: BoolProperty(
        name="Birimle eşleştir", default=True, update=_grid_auto_update,
        description="Izgara adımını seçili mm/cm/m veya inç/ft biriminin bir katı yapar")
    draw_step: FloatProperty(
        name="Adım", default=10.0, min=1e-6, soft_max=100000.0,
        unit='LENGTH', subtype='DISTANCE', description="Izgara adımı")
    draw_angle_snap: EnumProperty(
        name="Açı kilidi", default='FREE',
        items=[('FREE', "Serbest", "Açı serbest"),
               ('A15', "15°", "Kenarlar 15°'nin katlarına kilitlenir"),
               ('A45', "45°", "Kenarlar 45°'nin katlarına kilitlenir"),
               ('A90', "90°", "Yalnızca dik kenarlar")])
    draw_height: FloatProperty(
        name="Yükseklik", default=0.0, min=0.0, soft_max=100000.0,
        unit='LENGTH', subtype='DISTANCE',
        description="Kapalı alan Face'i bu kadar yükseltilir (0 = düz yüzey)")

    # --- fillet / chamfer ---
    fillet_mode: EnumProperty(
        name="Tür", default='FILLET',
        items=[('FILLET', "Fillet (Yuvarlak)", "", 'SPHERECURVE', 0),
               ('CHAMFER', "Chamfer (Pah)", "", 'MOD_BEVEL', 1)])
    fillet_radius: _dist("Yarıçap / Mesafe", "Köşe yuvarlama yarıçapı veya pah mesafesi", 5.0)
    fillet_segments: IntProperty(name="Segment", description="Eğrilik düzgünlüğü",
                                 default=8, min=1, max=64)
    fillet_target: EnumProperty(
        name="Uygulama", default='VERTICAL',
        items=[('VERTICAL', "Dikey köşeler", "Z eksenine paralel kenarlar (2D profilde tüm köşeler)"),
               ('ALL_EDGES', "Tüm kenarlar", ""),
               ('SELECTED', "Seçili (Edit Mode)", "Edit Mode'da seçtiğin köşe/kenarlar")])
    fillet_nondestructive: BoolProperty(
        name="Yıkıcı olmayan (Modifier)", default=False,
        description="Bevel modifier ekler; sonradan değiştirilebilir")

    # --- delik / kesim ---
    hole_shape: EnumProperty(
        name="Delik Şekli", default='CIRCLE',
        items=[('CIRCLE', "Daire", "", 'MESH_CIRCLE', 0),
               ('RECT', "Dikdörtgen", "", 'MESH_PLANE', 1),
               ('SQUARE', "Kare", "", 'MESH_GRID', 2),
               ('POLYGON', "Çokgen", "", 'MESH_CONE', 3)], update=_hole_update)
    hole_diameter: FloatProperty(name="Çap", default=10.0, min=1e-6, soft_max=100000.0,
                                 unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_w: FloatProperty(name="Genişlik", default=20.0, min=1e-6, soft_max=100000.0,
                          unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_l: FloatProperty(name="Uzunluk", default=10.0, min=1e-6, soft_max=100000.0,
                          unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_sides: IntProperty(name="Kenar", default=6, min=3, max=128, update=_hole_update)
    hole_segments: IntProperty(name="Segment", default=48, min=8, max=256, update=_hole_update)
    hole_face: EnumProperty(
        name="Yüz", default='PZ',
        items=[('PZ', "Üst (+Z)", ""), ('NZ', "Alt (-Z)", ""),
               ('PX', "Sağ (+X)", ""), ('NX', "Sol (-X)", ""),
               ('PY', "Arka (+Y)", ""), ('NY', "Ön (-Y)", "")], update=_hole_update)
    hole_origin: EnumProperty(
        name="Ölçü Başlangıcı", default='CENTER',
        items=[('CENTER', "Yüz merkezi", "X/Y ofsetleri yüzün ortasından ölçülür"),
               ('CORNER', "Yüz köşesi", "X/Y ofsetleri yüzün sol-alt köşesinden ölçülür")],
        update=_hole_update)
    hole_x: FloatProperty(name="X Ofset", default=0.0, unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_y: FloatProperty(name="Y Ofset", default=0.0, unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_through: BoolProperty(name="Boydan boya", default=True, update=_hole_update,
                               description="Through-all: kesici malzemenin tamamını deler")
    hole_depth: FloatProperty(name="Derinlik", default=5.0, min=1e-6, soft_max=100000.0,
                              unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_count_x: IntProperty(name="Adet X", default=1, min=1, max=200, update=_hole_update)
    hole_count_y: IntProperty(name="Adet Y", default=1, min=1, max=200, update=_hole_update)
    hole_spacing_x: FloatProperty(name="Aralık X", default=20.0, unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_spacing_y: FloatProperty(name="Aralık Y", default=20.0, unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_pat: EnumProperty(
        name="Dağılım", default='SINGLE',
        items=[('SINGLE', "Tek delik", "Tek kesim", 'X', 0),
               ('GRID', "Izgara", "Satır/sütun düzeni", 'GRID', 1),
               ('LINEAR', "Doğrusal", "Açılı bir doğru boyunca", 'MOD_ARRAY', 2),
               ('CIRCULAR', "Çember", "Çember veya yay üzerinde eşit dağılım", 'MESH_TORUS', 3),
               ('STAGGER', "Kaydırmalı", "Her ikinci satır yarım adım kaydırılır (petek düzeni)", 'MOD_LATTICE', 4),
               ('FRAME', "Çerçeve", "Dikdörtgen çevresi / köşeler", 'MOD_WIREFRAME', 5)],
        update=_hole_update)
    hole_lin_count: IntProperty(name="Adet", default=4, min=1, max=500, update=_hole_update)
    hole_lin_spacing: FloatProperty(name="Aralık", default=20.0, unit='LENGTH', subtype='DISTANCE',
                                    update=_hole_update)
    hole_lin_angle: FloatProperty(name="Doğru açısı", default=0.0, subtype='ANGLE',
                                  description="X ekseninden itibaren, yüz düzleminde", update=_hole_update)
    hole_circ_count: IntProperty(name="Adet", default=6, min=1, max=500, update=_hole_update)
    hole_circ_radius: FloatProperty(name="Çember yarıçapı", default=30.0, min=1e-6, soft_max=100000.0,
                                    unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_circ_span: FloatProperty(
        name="Toplam açı", default=math.radians(360), min=math.radians(1), max=math.radians(360),
        subtype='ANGLE', description="360° tam çember; daha azı yay (uçlar dahil)", update=_hole_update)
    hole_circ_start: FloatProperty(name="Başlangıç açısı", default=0.0, subtype='ANGLE',
                                   update=_hole_update)
    hole_rotate: BoolProperty(name="Delikleri merkeze döndür", default=True, update=_hole_update,
                              description="Dikdörtgen/çokgen delikler çember merkezine göre döner")
    hole_frame_w: FloatProperty(name="Çerçeve genişliği", default=80.0, min=1e-6, soft_max=100000.0,
                                unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    hole_frame_l: FloatProperty(name="Çerçeve uzunluğu", default=40.0, min=1e-6, soft_max=100000.0,
                                unit='LENGTH', subtype='DISTANCE', update=_hole_update)
    live_preview: BoolProperty(name="Canlı önizleme", default=True,
                               description="Önizleme varken ayarlar değişince kesici güncellenir")
    hole_apply: BoolProperty(name="Hemen uygula", default=True,
                             description="Kapalıysa Boolean modifier olarak kalır (yıkıcı olmayan)")
    hole_keep: BoolProperty(name="Kesiciyi sakla", default=False,
                            description="Kesici nesne CAD_Cutters koleksiyonunda kalır")

    # --- boolean / montaj ---
    bool_op: EnumProperty(
        name="İşlem", default='DIFFERENCE',
        items=[('DIFFERENCE', "Fark", "Aktif nesneden diğerlerini çıkar", 'SELECT_SUBTRACT', 0),
               ('UNION', "Birleşim", "", 'SELECT_EXTEND', 1),
               ('INTERSECT', "Kesişim", "", 'SELECT_INTERSECT', 2)])
    bool_apply: BoolProperty(name="Hemen uygula", default=True)
    bool_keep: BoolProperty(name="Kesicileri sakla", default=True)
    snap_x: BoolProperty(name="X", default=True)
    snap_y: BoolProperty(name="Y", default=True)
    snap_z: BoolProperty(name="Z", default=True)
    snap_mode: EnumProperty(
        name="Tür", default='CENTER',
        items=[('CENTER', "Merkez - Merkez", ""),
               ('FACE_POS', "Yüz - Yüz (+ tarafına)", "Taşınan nesne hedefin + yüzüne dayanır"),
               ('FACE_NEG', "Yüz - Yüz (- tarafına)", "Taşınan nesne hedefin - yüzüne dayanır"),
               ('EDGE_MIN', "Kenar - Kenar (Min)", "Min kenarlar hizalanır"),
               ('EDGE_MAX', "Kenar - Kenar (Max)", "Max kenarlar hizalanır")])
    snap_gap: FloatProperty(name="Boşluk", default=0.0, unit='LENGTH', subtype='DISTANCE')

    # --- araçlar ---
    show_hud: BoolProperty(name="Ölçü HUD", default=True,
                           description="Aktif nesnenin ölçülerini 3D görünümde renkli çizgilerle göster")
    clean_dist: FloatProperty(name="Birleştirme mesafesi", default=0.001, min=0.0,
                              unit='LENGTH', subtype='DISTANCE')
    clean_ngon: EnumProperty(
        name="Ngon / Tri", default='KEEP',
        items=[('KEEP', "Olduğu gibi", ""), ('QUADS', "Üçgenleri dörtgene çevir", ""),
               ('TRIS', "Hepsini üçgenle", "")])
    clean_dissolve: FloatProperty(name="Düzlemsel çözme açısı", default=0.5, min=0.0, max=30.0)


# --------------------------------------------------------------------------
# Operatörler
# --------------------------------------------------------------------------
class CADP_OT_set_units(Operator):
    bl_idname = "cadp.set_units"
    bl_label = "Birimi Ayarla"
    bl_description = ("Sahne birimini seçilen birime ayarlar. Panelde girdiğin ölçüler "
                      "fiziksel boyutlarını korur; sahnedeki mevcut nesneler değişmez")

    unit: EnumProperty(
        name="Birim", default='MM',
        items=[(k, v[3], "") for k, v in UNIT_PRESETS.items()])

    def execute(self, context):
        system, scale, unit, name = UNIT_PRESETS[self.unit]
        us = context.scene.unit_settings
        us.system = system
        us.scale_length = scale
        us.length_unit = unit
        sync_units(context.scene)
        sync_grid_step(context.scene)
        for win in context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == 'VIEW_3D':
                    for sp in area.spaces:
                        if sp.type == 'VIEW_3D':
                            sp.clip_start = 1e-4 / scale   # 0.1 mm
                            sp.clip_end = 100.0 / scale    # 100 m
        self.report({'INFO'}, "Birim: %s" % name)
        return {'FINISHED'}


class CADP_OT_create_shape(Operator):
    bl_idname = "cadp.create_shape"
    bl_label = "Şekli Oluştur"
    bl_description = "Girilen ölçülerle tam boyutlu şekil oluşturur"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        p = context.scene.cadp
        to_object_mode(context)
        s = p.shape_type
        if s in {'RECT', 'ELLIPSE'} and (p.width <= 0 or p.length <= 0):
            self.report({'ERROR'}, "Genişlik ve uzunluk pozitif olmalı")
            return {'CANCELLED'}
        if s == 'SQUARE' and p.width <= 0:
            self.report({'ERROR'}, "Kenar uzunluğu pozitif olmalı")
            return {'CANCELLED'}
        if s in {'POLYGON', 'CIRCLE'} and p.radius <= 0:
            self.report({'ERROR'}, "Yarıçap pozitif olmalı")
            return {'CANCELLED'}

        pts, we, le = profile_points(s, p.width, p.length, p.radius, p.sides, p.segments)
        h = p.thickness
        # referans
        if p.align_to == 'ACTIVE' and context.active_object:
            rmn, rmx = world_bbox(context.active_object)
            rc = (rmn + rmx) / 2
        else:
            rmn = rmx = rc = context.scene.cursor.location.copy()
        if p.align == 'CENTER':
            loc = Vector((rc.x, rc.y, rc.z - h / 2))
        elif p.align == 'BOTTOM_LEFT':
            loc = Vector((rmn.x + we / 2, rmn.y + le / 2, rmn.z))
        else:
            loc = Vector((rmx.x - we / 2, rmx.y - le / 2, rmx.z - h))

        # dizi yerleşimleri: (nesne orijini, dönüş)
        n = array_count(p)
        if n > MAX_ARRAY:
            self.report({'ERROR'}, "Dizi çok büyük (%d). En fazla %d nesne." % (n, MAX_ARRAY))
            return {'CANCELLED'}
        if p.arr_mode == 'CIRCULAR':
            hv = Vector((0, 0, h / 2))
            placements = [(rc + off - eul.to_matrix() @ hv, eul) for off, eul in circular_items(p)]
        elif p.arr_mode in {'GRID', 'LINEAR'}:
            placements = [(loc + o, Euler()) for o in grid_offsets(p, (we, le, h))]
        else:
            placements = [(loc, Euler())]

        label = dict(RECT="Dikdortgen", SQUARE="Kare", POLYGON="Cokgen",
                     CIRCLE="Daire", ELLIPSE="Elips")[s]
        mesh = bpy.data.meshes.new(label)
        bm = prism_bmesh(pts, h)
        bm.to_mesh(mesh)
        bm.free()

        group = context.collection
        if n > 1 and p.arr_group:
            group = bpy.data.collections.new("Dizi_" + label)
            context.collection.children.link(group)
        for o in context.selected_objects:
            o.select_set(False)
        first = None
        for k, (ploc, eul) in enumerate(placements):
            me = mesh if (k == 0 or p.arr_linked) else mesh.copy()
            obj = bpy.data.objects.new(label, me)
            obj.location = ploc
            obj.rotation_euler = eul
            obj["cadp_shape"] = s
            group.objects.link(obj)
            obj.select_set(True)
            if first is None:
                first = obj
        context.view_layer.objects.active = first
        if n > 1:
            self.report({'INFO'}, "%d adet %s oluşturuldu: %s x %s x %s" % (
                n, label, fmt(context, we), fmt(context, le), fmt(context, h)))
        else:
            self.report({'INFO'}, "%s oluşturuldu: %s x %s x %s" % (
                label, fmt(context, we), fmt(context, le), fmt(context, h)))
        return {'FINISHED'}


class CADP_OT_duplicate_array(Operator):
    bl_idname = "cadp.duplicate_array"
    bl_label = "Seçili Nesneyi Çoğalt"
    bl_description = "Aktif nesneyi seçili dizi düzenine göre kopyalar (çember merkezi: 3D imleç)"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.scene.cadp.arr_mode != 'NONE'

    def execute(self, context):
        p = context.scene.cadp
        to_object_mode(context)
        src = context.active_object
        n = array_count(p)
        if n > MAX_ARRAY:
            self.report({'ERROR'}, "Dizi çok büyük (%d). En fazla %d nesne." % (n, MAX_ARRAY))
            return {'CANCELLED'}
        mn, mx = world_bbox(src)
        size = mx - mn
        bc = (mn + mx) / 2
        mats = []
        if p.arr_mode == 'CIRCULAR':
            C = context.scene.cursor.location.copy()
            for off, eul in circular_items(p):
                mats.append(Matrix.Translation(C + off) @ eul.to_matrix().to_4x4()
                            @ Matrix.Translation(-bc) @ src.matrix_world)
        else:
            for o in grid_offsets(p, size):
                if o.length < 1e-12:
                    continue  # orijinal nesnenin yeri
                mats.append(Matrix.Translation(o) @ src.matrix_world)
        if not mats:
            self.report({'WARNING'}, "Oluşturulacak kopya yok (adetleri artır)")
            return {'CANCELLED'}

        group = src.users_collection[0] if src.users_collection else context.collection
        if p.arr_group and len(mats) > 1:
            group = bpy.data.collections.new("Dizi_" + src.name)
            context.collection.children.link(group)
        for o in context.selected_objects:
            o.select_set(False)
        for M in mats:
            ob = src.copy()
            if src.data is not None and not p.arr_linked:
                ob.data = src.data.copy()
            ob.matrix_world = M
            group.objects.link(ob)
            ob.select_set(True)
        self.report({'INFO'}, "%d kopya oluşturuldu" % len(mats))
        return {'FINISHED'}


def build_sketch(context, pts, closed, plane, height):
    # çizimden mesh nesnesi üretir; hata olursa ValueError fırlatır
    u, v, nrm = plane_axes(plane)
    n = len(pts)
    kind = sketch_kind(n, closed)
    origin = pts[0].copy()
    loc = [q - origin for q in pts]
    total, area = sketch_metrics(pts, kind == 'FACE', u, v)
    if kind == 'FACE':
        p2 = [(q.dot(u), q.dot(v)) for q in loc]
        if abs(poly_area(p2)) < 1e-9 * total * total:
            raise ValueError("Noktalar aynı doğru üzerinde, alan oluşmuyor")
        if poly_self_intersects(p2):
            raise ValueError("Kenarlar birbirini kesiyor, yüzey oluşturulamaz")
    to_object_mode(context)
    bm = bmesh.new()
    verts = [bm.verts.new(q) for q in loc]
    try:
        if kind == 'EDGE':
            bm.edges.new(verts)
            name = "Kenar"
        elif kind == 'POLY':
            for i in range(n - 1):
                bm.edges.new((verts[i], verts[i + 1]))
            name = "Cizgi"
        elif kind == 'FACE':
            face = bm.faces.new(verts)
            face.normal_update()
            if face.normal.dot(nrm) < 0:
                face.normal_flip()
            if height > 0:
                res = bmesh.ops.extrude_face_region(bm, geom=[face])
                vs = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
                bmesh.ops.translate(bm, vec=nrm * height, verts=vs)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            name = "Yuzey"
        else:
            name = "Vertex"
    except ValueError as e:
        bm.free()
        raise ValueError("Geometri oluşturulamadı: %s" % e)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    context.collection.objects.link(obj)
    for o in context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj
    if kind == 'FACE':
        return "Face oluşturuldu: alan %s" % fmt_area(context, area)
    if kind == 'EDGE':
        return "Edge oluşturuldu: %s" % fmt(context, total)
    if kind == 'POLY':
        return "%d kenarlı çizgi oluşturuldu: %s" % (n - 1, fmt(context, total))
    return "Vertex oluşturuldu"


NAV_EVENTS = {'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE', 'WHEELINMOUSE',
              'WHEELOUTMOUSE', 'TRACKPADPAN', 'TRACKPADZOOM', 'NDOF_MOTION'}
REGION_FLAGS = {'UI': 'show_region_ui', 'TOOLS': 'show_region_toolbar',
                'HEADER': 'show_region_header', 'TOOL_HEADER': 'show_region_tool_header'}


class CADP_OT_draw_modal(Operator):
    bl_idname = "cadp.draw_modal"
    bl_label = "Fare ile Çiz"
    bl_description = ("Görünümde fareyle tıklayarak çiz: tek nokta Vertex, iki nokta Edge, "
                      "kapalı alan Face olur. Nokta koyduktan sonra sayı yazıp Enter'a basarak ölçü gir")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return (context.area is not None and context.area.type == 'VIEW_3D'
                and not SK.active)

    def invoke(self, context, event):
        p = context.scene.cadp
        area = context.area
        region = next((r for r in area.regions if r.type == 'WINDOW'), None)
        space = area.spaces.active
        if region is None or space is None or space.type != 'VIEW_3D':
            self.report({'ERROR'}, "3D Görünüm bulunamadı")
            return {'CANCELLED'}
        self._area, self._region, self._space = area, region, space
        self._rv3d = space.region_3d
        SK.reset()
        SK.active = True
        SK.plane = p.draw_plane
        SK.origin = context.scene.cursor.location.copy()
        # Çizime başlamadan görünümü seçili düzleme otomatik hizala.
        align_view_to_plane(self._rv3d, SK.plane, SK.origin)
        self._refresh(context, event)
        self._status(context)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    # ---- yardımcılar
    def _inside(self, event):
        r = self._region
        mx, my = event.mouse_x, event.mouse_y
        if not (r.x <= mx < r.x + r.width and r.y <= my < r.y + r.height):
            return False
        for r2 in self._area.regions:
            flag = REGION_FLAGS.get(r2.type)
            if flag is None or not getattr(self._space, flag, False):
                continue
            if r2.x <= mx < r2.x + r2.width and r2.y <= my < r2.y + r2.height:
                return False  # kenar çubuğu / araç çubuğu üzerinde
        return True

    def _typed_len(self, context):
        if not SK.typed:
            return None
        try:
            val = float(SK.typed)
        except ValueError:
            return None
        return unit_to_bu(context, val) if val > 0 else None

    def _refresh(self, context, event):
        p = context.scene.cadp
        u, v, n = plane_axes(SK.plane)
        mx = event.mouse_x - self._region.x
        my = event.mouse_y - self._region.y
        SK.near_first = False
        raw = mouse_to_plane(self._region, self._rv3d, (mx, my), SK.origin, n)
        if raw is None:
            SK.cur = None
            return
        last = SK.pts[-1] if SK.pts else None
        grid = p.draw_step if p.draw_grid else 0.0
        cur = apply_snaps(raw, last, u, v, SK.origin,
                          math.radians(ANGLE_SNAP[p.draw_angle_snap]), grid)
        if len(SK.pts) >= 3:
            f2 = view3d_utils.location_3d_to_region_2d(self._region, self._rv3d, SK.pts[0])
            if f2 is not None and (f2 - Vector((mx, my))).length < 14.0:
                cur = SK.pts[0].copy()
                SK.near_first = True
        L = self._typed_len(context)
        if L and last is not None:
            cur = dir_point(last, cur, L, u)
            SK.near_first = False
        SK.cur = cur

    def _status(self, context):
        p = context.scene.cadp
        info = "Nokta: %d" % len(SK.pts)
        if SK.pts and SK.cur is not None:
            u, v, _n = plane_axes(SK.plane)
            d = SK.cur - SK.pts[-1]
            a = math.degrees(math.atan2(d.dot(v), d.dot(u))) % 360.0
            info += "   Uzunluk: %s   Açı: %g°" % (fmt(context, d.length), round(a, 1))
        if SK.typed:
            info += "   Yazılan: %s_" % SK.typed
        if p.draw_angle_snap != 'FREE':
            info += "   Kilit: %d°" % ANGLE_SNAP[p.draw_angle_snap]
        self._area.header_text_set(
            "ÇİZİM · Sol tık: nokta · Sayı+Enter: ölçü · C: kapat · O: açı kilidi · "
            "Sağ tık/Enter: bitir · Esc: iptal    |    " + info)

    def _end(self, context, cancelled=False):
        SK.active = False
        SK.reset()
        try:
            self._area.header_text_set(None)
            self._area.tag_redraw()
        except Exception:
            pass
        return {'CANCELLED'} if cancelled else {'FINISHED'}

    def _add(self, context, pt):
        pts = SK.pts
        if pts and (pt - pts[-1]).length < 1e-9:
            self.report({'WARNING'}, "Kenar uzunluğu sıfır olamaz")
            return {'RUNNING_MODAL'}
        if len(pts) >= 2 and (pt - pts[0]).length < 1e-6 * max(1.0, max(abs(c) for c in pt)):
            if len(pts) < 3:
                self.report({'WARNING'}, "Kapalı alan için en az 3 nokta gerekir")
                return {'RUNNING_MODAL'}
            SK.closed = True
            return self._finish(context)
        pts.append(pt.copy())
        SK.typed = ""
        self._status(context)
        return {'RUNNING_MODAL'}

    def _finish(self, context):
        if not SK.pts:
            return self._end(context, cancelled=True)
        p = context.scene.cadp
        try:
            msg = build_sketch(context, list(SK.pts), SK.closed, SK.plane, p.draw_height)
        except ValueError as e:
            self.report({'ERROR'}, str(e))
            SK.closed = False
            return {'RUNNING_MODAL'}
        self.report({'INFO'}, msg)
        return self._end(context)

    # ---- olay döngüsü
    def modal(self, context, event):
        try:
            self._area.tag_redraw()
        except ReferenceError:
            return self._end(context, cancelled=True)
        p = context.scene.cadp
        t = event.type

        if t == 'ESC' and event.value == 'PRESS':
            return self._end(context, cancelled=True)
        if t in NAV_EVENTS or (t.startswith('NUMPAD_') and not SK.pts):
            return {'PASS_THROUGH'}
        if not self._inside(event):
            return {'PASS_THROUGH'}

        if t in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            self._refresh(context, event)
            self._status(context)
            return {'RUNNING_MODAL'}
        if event.value != 'PRESS':
            return {'RUNNING_MODAL'}

        if t == 'LEFTMOUSE':
            self._refresh(context, event)
            if SK.cur is not None:
                return self._add(context, SK.cur)
            return {'RUNNING_MODAL'}
        if t in {'RET', 'NUMPAD_ENTER'}:
            if SK.typed:
                if self._typed_len(context) and SK.cur is not None and SK.pts:
                    return self._add(context, SK.cur)
                return {'RUNNING_MODAL'}
            return self._finish(context)
        if t == 'RIGHTMOUSE':
            return self._finish(context)
        if t == 'C':
            if len(SK.pts) < 3:
                self.report({'WARNING'}, "Kapatmak için en az 3 nokta gerekir")
                return {'RUNNING_MODAL'}
            SK.closed = True
            return self._finish(context)
        if t == 'O':
            i = ANGLE_ORDER.index(p.draw_angle_snap)
            p.draw_angle_snap = ANGLE_ORDER[(i + 1) % len(ANGLE_ORDER)]
            self._refresh(context, event)
            self._status(context)
            return {'RUNNING_MODAL'}
        if t == 'BACK_SPACE':
            if SK.typed:
                SK.typed = SK.typed[:-1]
            elif SK.pts:
                SK.pts.pop()
                SK.closed = False
            self._refresh(context, event)
            self._status(context)
            return {'RUNNING_MODAL'}
        ch = event.unicode
        if ch and ch in "0123456789.,":
            if SK.pts:
                ch = "." if ch == "," else ch
                if not (ch == "." and "." in SK.typed) and len(SK.typed) < 12:
                    SK.typed += ch
                self._refresh(context, event)
                self._status(context)
            return {'RUNNING_MODAL'}
        return {'RUNNING_MODAL'}


class CADP_OT_fillet(Operator):
    bl_idname = "cadp.fillet"
    bl_label = "Uygula"
    bl_description = "Köşelere fillet veya chamfer uygular"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.active_object and context.active_object.type == 'MESH'

    def execute(self, context):
        obj = context.active_object
        p = context.scene.cadp
        r = p.fillet_radius
        segs = 1 if p.fillet_mode == 'CHAMFER' else p.fillet_segments
        if r <= 0:
            self.report({'ERROR'}, "Yarıçap pozitif olmalı")
            return {'CANCELLED'}
        bm, in_edit = edit_bmesh(obj)
        try:
            bm.verts.ensure_lookup_table()
            if not bm.verts:
                self.report({'ERROR'}, "Mesh boş")
                return {'CANCELLED'}
            co = [v.co for v in bm.verts]
            ext = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
            flat = ext[2] < 1e-6
            use_verts = False
            if p.fillet_target == 'SELECTED':
                geom = [e for e in bm.edges if e.select]
                if not geom:
                    geom = [v for v in bm.verts if v.select]
                    use_verts = True
                axes = ext
            elif p.fillet_target == 'ALL_EDGES':
                geom = list(bm.edges)
                axes = ext
            else:
                if flat:
                    geom = list(bm.verts)
                    use_verts = True
                else:
                    geom = []
                    for e in bm.edges:
                        ln = e.calc_length()
                        if ln > 1e-9 and abs((e.verts[0].co - e.verts[1].co).z) / ln > 0.999:
                            geom.append(e)
                axes = ext[:2]
            if not geom:
                self.report({'ERROR'}, "Uygulanacak köşe/kenar bulunamadı (Edit Mode'da seç)")
                return {'CANCELLED'}
            nz = [a for a in axes if a > 1e-6]
            if nz and 2 * r > min(nz) + 1e-9:
                self.report({'ERROR'}, "Yarıçap çok büyük (en küçük ölçünün yarısını geçemez: %s)"
                            % fmt(context, min(nz) / 2))
                return {'CANCELLED'}

            if p.fillet_nondestructive:
                name = "CAD_Fillet" if p.fillet_mode == 'FILLET' else "CAD_Chamfer"
                if use_verts:
                    layer = bm.verts.layers.float.get("bevel_weight_vert") or \
                        bm.verts.layers.float.new("bevel_weight_vert")
                else:
                    layer = bm.edges.layers.float.get("bevel_weight_edge") or \
                        bm.edges.layers.float.new("bevel_weight_edge")
                for g in geom:
                    g[layer] = 1.0
                m = obj.modifiers.new(name, 'BEVEL')
                m.width = r
                m.segments = segs
                m.profile = 0.5
                m.limit_method = 'WEIGHT'
                m.affect = 'VERTICES' if use_verts else 'EDGES'
                m.use_clamp_overlap = True
                self.report({'INFO'}, "%s modifier eklendi" % name)
            else:
                res = bmesh.ops.bevel(
                    bm, geom=geom, offset=r, offset_type='OFFSET', segments=segs,
                    profile=0.5, affect='VERTICES' if use_verts else 'EDGES',
                    clamp_overlap=True)
                if not res.get('faces'):
                    self.report({'ERROR'}, "İşlem sonuç üretmedi, yarıçapı küçült")
                    return {'CANCELLED'}
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
                self.report({'INFO'}, "%d köşe/kenara uygulandı" % len(geom))
        finally:
            commit_bmesh(obj, bm, in_edit)
        return {'FINISHED'}


class CADP_OT_apply_modifiers(Operator):
    bl_idname = "cadp.apply_modifiers"
    bl_label = "CAD Modifier'larını Uygula"
    bl_description = "Aktif nesnedeki CAD_ ile başlayan modifier'ları kalıcı hale getirir"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob and ob.type == 'MESH' and any(m.name.startswith("CAD_") for m in ob.modifiers)

    def execute(self, context):
        ob = context.active_object
        to_object_mode(context)
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        n = 0
        for m in [m for m in ob.modifiers if m.name.startswith("CAD_")]:
            with context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=m.name)
            n += 1
        self.report({'INFO'}, "%d modifier uygulandı" % n)
        return {'FINISHED'}


MAX_HOLES = 1000


def hole_pat_count(p):
    m = p.hole_pat
    if m in {'GRID', 'STAGGER'}:
        return p.hole_count_x * p.hole_count_y
    if m == 'LINEAR':
        return p.hole_lin_count
    if m == 'CIRCULAR':
        return p.hole_circ_count
    if m == 'FRAME':
        nx, ny = max(2, p.hole_count_x), max(2, p.hole_count_y)
        return 2 * nx + 2 * (ny - 2)
    return 1


def hole_positions(p):
    """Delik merkezleri: (x, y, açı). Koordinatlar yüzün A/B eksenlerinde, X/Y ofset noktasına göredir."""
    m = p.hole_pat
    x0, y0 = p.hole_x, p.hole_y
    out = []
    if m in {'GRID', 'STAGGER'}:
        for j in range(p.hole_count_y):
            shift = p.hole_spacing_x / 2 if (m == 'STAGGER' and j % 2) else 0.0
            for i in range(p.hole_count_x):
                out.append((x0 + i * p.hole_spacing_x + shift, y0 + j * p.hole_spacing_y, 0.0))
    elif m == 'LINEAR':
        a = p.hole_lin_angle
        for i in range(p.hole_lin_count):
            out.append((x0 + i * p.hole_lin_spacing * math.cos(a),
                        y0 + i * p.hole_lin_spacing * math.sin(a), 0.0))
    elif m == 'CIRCULAR':
        n, span, start, R = p.hole_circ_count, p.hole_circ_span, p.hole_circ_start, p.hole_circ_radius
        full = span >= math.radians(359.99)
        for i in range(n):
            if n == 1:
                t = start
            elif full:
                t = start + span * i / n
            else:
                t = start + span * i / (n - 1)
            out.append((x0 + R * math.cos(t), y0 + R * math.sin(t), t if p.hole_rotate else 0.0))
    elif m == 'FRAME':
        w, l = p.hole_frame_w, p.hole_frame_l
        nx, ny = max(2, p.hole_count_x), max(2, p.hole_count_y)
        hw, hl = w / 2, l / 2
        pts = []
        for i in range(nx):
            x = -hw + w * i / (nx - 1)
            pts += [(x, -hl), (x, hl)]
        for j in range(1, ny - 1):
            y = -hl + l * j / (ny - 1)
            pts += [(-hw, y), (hw, y)]
        out = [(x0 + x, y0 + y, 0.0) for x, y in pts]
    else:
        out.append((x0, y0, 0.0))
    return out


def make_cutter(context, target, name, existing=None):
    p = context.scene.cadp
    normal, axis, (ai, bi) = FACES[p.hole_face]
    mn, mx = local_bbox(target)
    extent = mx[axis] - mn[axis]
    margin = max((mx - mn).length * 0.01, 1e-6)

    through = p.hole_through or p.hole_depth >= extent
    depth = extent + margin if through else p.hole_depth

    n = Vector(normal)
    d = -n
    A = Vector((0, 0, 0)); A[ai] = 1.0
    B = Vector((0, 0, 0)); B[bi] = 1.0
    Bp = d.cross(A)
    sgn = B.dot(Bp)
    rot = Matrix((A, Bp, d)).transposed()

    c = (mn + mx) / 2
    p0 = Vector(c)
    p0[axis] = mx[axis] if normal[axis] > 0 else mn[axis]
    if p.hole_origin == 'CORNER':
        p0[ai] = mn[ai]
        p0[bi] = mn[bi]

    # delik profili (delik merkezi etrafında)
    if p.hole_shape == 'CIRCLE':
        r = p.hole_diameter / 2
        pts = [(r * math.cos(2 * math.pi * i / p.hole_segments),
                r * math.sin(2 * math.pi * i / p.hole_segments)) for i in range(p.hole_segments)]
    elif p.hole_shape == 'POLYGON':
        r = p.hole_diameter / 2
        pts = [(r * math.cos(2 * math.pi * i / p.hole_sides + math.pi / 2),
                r * math.sin(2 * math.pi * i / p.hole_sides + math.pi / 2)) for i in range(p.hole_sides)]
    elif p.hole_shape == 'SQUARE':
        hw = p.hole_w / 2
        pts = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    else:
        hw, hl = p.hole_w / 2, p.hole_l / 2
        pts = [(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)]

    positions = hole_positions(p)
    if len(positions) > MAX_HOLES:
        raise ValueError("Çok fazla delik (%d). En fazla %d." % (len(positions), MAX_HOLES))
    bm = bmesh.new()
    for hx, hy, ang in positions:
        a = ang * sgn  # kesici yerel Y ekseni bazı yüzlerde ters
        ca, sa = math.cos(a), math.sin(a)
        verts = [bm.verts.new((hx + x * ca - y * sa, hy * sgn + x * sa + y * ca, -margin))
                 for x, y in pts]
        f = bm.faces.new(verts)
        res = bmesh.ops.extrude_face_region(bm, geom=[f])
        vs = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(0, 0, depth + margin), verts=vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if existing:
        old = existing.data
        existing.data = mesh
        bpy.data.meshes.remove(old)
        ob = existing
    else:
        ob = bpy.data.objects.new(name, mesh)
        coll = get_cutter_collection(context)
        coll.objects.link(ob)
        ob.display_type = 'WIRE'
        ob.hide_render = True
        ob.color = (1.0, 0.3, 0.1, 1.0)
    ob["cadp_target"] = target.name
    ob.matrix_world = target.matrix_world @ (Matrix.Translation(p0) @ rot.to_4x4())
    return ob


def clear_preview():
    pv = bpy.data.objects.get(PREVIEW)
    if pv:
        mesh = pv.data
        bpy.data.objects.remove(pv, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


class CADP_OT_hole_preview(Operator):
    bl_idname = "cadp.hole_preview"
    bl_label = "Önizle"
    bl_description = "Kesicinin yerini tel kafes olarak göster"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob and ob.type == 'MESH' and not ob.name.startswith("CAD_Preview")

    def execute(self, context):
        to_object_mode(context)
        tgt = context.active_object
        if ensure_scale_applied(context, tgt):
            self.report({'INFO'}, "Ölçek (scale) uygulandı")
        clear_preview()
        try:
            make_cutter(context, tgt, PREVIEW)
        except ValueError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        context.view_layer.objects.active = tgt
        return {'FINISHED'}


class CADP_OT_hole_clear(Operator):
    bl_idname = "cadp.hole_clear"
    bl_label = "Önizlemeyi Temizle"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        clear_preview()
        return {'FINISHED'}


class CADP_OT_hole_cut(Operator):
    bl_idname = "cadp.hole_cut"
    bl_label = "Deliği Aç"
    bl_description = "Girilen ofsetlerde deliği/kesimi uygular"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob and ob.type == 'MESH' and not ob.name.startswith("CAD_Preview")

    def execute(self, context):
        p = context.scene.cadp
        to_object_mode(context)
        tgt = context.active_object
        ensure_scale_applied(context, tgt)
        clear_preview()
        try:
            cutter = make_cutter(context, tgt, "Kesici_Delik")
        except ValueError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        try:
            apply_boolean(context, tgt, cutter, 'DIFFERENCE', p.hole_apply)
        except Exception as e:
            bpy.data.objects.remove(cutter, do_unlink=True)
            self.report({'ERROR'}, "Kesim başarısız: %s" % e)
            return {'CANCELLED'}
        if p.hole_apply and not p.hole_keep:
            mesh = cutter.data
            bpy.data.objects.remove(cutter, do_unlink=True)
            bpy.data.meshes.remove(mesh)
        context.view_layer.objects.active = tgt
        tgt.select_set(True)
        self.report({'INFO'}, "Delik açıldı")
        return {'FINISHED'}


# --------------------------------------------------------------------------
# Yüzey üzerinde fareyle çizerek delik açma
# --------------------------------------------------------------------------
def _mouse_surface_hit(context, event, region, rv3d, target):
    """Fare ışınını yalnızca hedef mesh üzerinde test et.

    Sahne ray-cast'i önizleme/kesici kafesine çarpabildiği için çizim sırasında
    sonraki tıklamalar hedefe ulaşmıyordu. Hedefin evaluated mesh'ini doğrudan
    ray-cast ederek diğer nesneleri devre dışı bırakıyoruz.
    """
    coord = (event.mouse_x - region.x, event.mouse_y - region.y)
    ray_origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)
    ray_direction = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)
    depsgraph = context.evaluated_depsgraph_get()
    evaluated = target.evaluated_get(depsgraph)
    matrix = evaluated.matrix_world
    try:
        inv = matrix.inverted()
        normal_matrix = matrix.to_3x3().inverted().transposed()
    except Exception:
        return None, None
    local_origin = inv @ ray_origin
    local_direction = (inv.to_3x3() @ ray_direction).normalized()
    hit, local_loc, local_normal, _face = evaluated.ray_cast(
        local_origin, local_direction, distance=1.0e30)
    if not hit:
        return None, None
    world_loc = matrix @ local_loc
    world_normal = (normal_matrix @ local_normal).normalized()
    return world_loc, world_normal


def _mouse_hole_profile(shape, points, current, normal, sides=6, segments=48):
    """Yüzey üzerindeki fare noktalarından dünya koordinatlı kapalı profil üretir."""
    if not points:
        return []
    center = points[0]
    rot = normal.to_track_quat('Z', 'Y')
    u = rot @ Vector((1, 0, 0))
    v = rot @ Vector((0, 1, 0))
    if shape == 'POLYGON':
        return list(points) if current is None else list(points) + [current]
    if current is None:
        return []
    delta = current - center
    dx, dy = delta.dot(u), delta.dot(v)
    if shape == 'CIRCLE':
        radius = math.hypot(dx, dy)
        if radius < 1e-7:
            return []
        return [center + radius * (math.cos(2*math.pi*i/segments)*u + math.sin(2*math.pi*i/segments)*v)
                for i in range(segments)]
    if shape == 'SQUARE':
        side = max(abs(dx), abs(dy))
        dx = math.copysign(side, dx if abs(dx) > 1e-12 else 1.0)
        dy = math.copysign(side, dy if abs(dy) > 1e-12 else 1.0)
    if abs(dx) < 1e-7 or abs(dy) < 1e-7:
        return []
    return [center, center + dx*u, center + dx*u + dy*v, center + dy*v]


def _make_world_cutter(context, target, profile, normal, name=PREVIEW):
    if len(profile) < 3:
        raise ValueError("Delik profili için en az 3 nokta gerekir")
    depth = (world_bbox(target)[1] - world_bbox(target)[0]).length + 0.02
    if not context.scene.cadp.hole_through:
        depth = context.scene.cadp.hole_depth
    if depth <= 1e-8:
        raise ValueError("Delik derinliği sıfırdan büyük olmalı")
    # Başlangıç yüzeyinin biraz dışından başlayıp nesnenin içine doğru kes.
    margin = max(depth * 0.01, 1e-5)
    start = [q + normal * margin for q in profile]
    bm = bmesh.new()
    try:
        verts = [bm.verts.new(tuple(q)) for q in start]
        face = bm.faces.new(verts)
        face.normal_update()
        if face.normal.dot(normal) < 0:
            face.normal_flip()
        result = bmesh.ops.extrude_face_region(bm, geom=[face])
        extruded = [g for g in result['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=extruded, vec=-normal * (depth + margin))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
    finally:
        bm.free()
    old = bpy.data.objects.get(name)
    if old:
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    cutter = bpy.data.objects.new(name, mesh)
    get_cutter_collection(context).objects.link(cutter)
    cutter.display_type = 'WIRE'
    cutter.hide_render = True
    cutter.color = (1.0, 0.25, 0.05, 1.0)
    cutter["cadp_target"] = target.name
    return cutter


class CADP_OT_draw_hole(Operator):
    bl_idname = "cadp.draw_hole"
    bl_label = "Fareyle Yüzeye Delik Çiz"
    bl_description = "Yüzeye fareyle şekil çiz; kesim kalıcı uygulanır ve kesici kafese bağlı kalmaz"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return (context.area is not None and context.area.type == 'VIEW_3D'
                and ob is not None and ob.type == 'MESH' and ob.name != PREVIEW)

    def invoke(self, context, event):
        self.target = context.active_object
        self.shape = context.scene.cadp.hole_shape
        self.region = next((r for r in context.area.regions if r.type == 'WINDOW'), None)
        self.rv3d = context.area.spaces.active.region_3d
        if self.region is None:
            self.report({'ERROR'}, "3D görünüm bölgesi bulunamadı")
            return {'CANCELLED'}
        to_object_mode(context)
        clear_preview()
        self.points = []
        self.current = None
        self.normal = None
        self.profile = []
        self._header = context.area
        self._header.header_text_set(
            "YÜZEYDE DELİK · Sol tık: başlangıç/köşe · Daire/Dikdörtgen/Kare: sürükle ve sol tık · "
            "Çokgen: köşeleri tıkla, sağ tıkla bitir · Esc: iptal")
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _update_preview(self, context, event):
        loc, nrm = _mouse_surface_hit(context, event, self.region, self.rv3d, self.target)
        if loc is None:
            self.current = None
            return
        if self.normal is None:
            self.current = loc
            return
        # İlk tıklamadan sonra aynı düzlem üzerinde kal; yüzey eğriliğinde bile profil düzlemsel olur.
        loc = loc - self.normal * ((loc - self.points[0]).dot(self.normal))
        self.current = loc
        self.profile = _mouse_hole_profile(self.shape, self.points, loc, self.normal,
                                           context.scene.cadp.hole_sides,
                                           context.scene.cadp.hole_segments)
        if len(self.profile) >= 3:
            try:
                _make_world_cutter(context, self.target, self.profile, self.normal)
            except Exception:
                pass

    def _finish(self, context):
        try:
            if self.shape == 'POLYGON':
                profile = list(self.points)
            else:
                profile = list(self.profile)
            if len(profile) < 3:
                self.report({'WARNING'}, "Geçerli bir kapalı şekil çizilmedi")
                clear_preview()
                self._header.header_text_set(None)
                return {'CANCELLED'}
            # Son önizlemeyi silip yalnızca kesinleşen profil üzerinden kesici üret.
            clear_preview()
            cutter = _make_world_cutter(context, self.target, profile, self.normal)
            p = context.scene.cadp
            # Fareyle çizilen kesimi kalıcı geometriye dönüştür. Modifier
            # uygulanmadan kesici kafes silinirse kesim de kaybolur.
            # Bu çizim aracı Boolean'ı her zaman hemen uygular.
            apply_boolean(context, self.target, cutter, 'DIFFERENCE', True)
            if p.hole_keep:
                cutter.name = "CAD_Cizim_Delik_Kesici"
                stash_cutter(context, cutter)
            else:
                mesh = cutter.data
                bpy.data.objects.remove(cutter, do_unlink=True)
                if mesh and mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            for ob in context.selected_objects:
                ob.select_set(False)
            self.target.select_set(True)
            context.view_layer.objects.active = self.target
            self.report({'INFO'}, "Fareyle çizilen delik başarıyla açıldı")
            self._header.header_text_set(None)
            return {'FINISHED'}
        except Exception as exc:
            clear_preview()
            self.report({'ERROR'}, "Delik kesimi başarısız: %s" % exc)
            self._header.header_text_set(None)
            return {'CANCELLED'}

    def modal(self, context, event):
        self._header.tag_redraw()
        if event.type == 'ESC' and event.value == 'PRESS':
            clear_preview()
            self._header.header_text_set(None)
            return {'CANCELLED'}
        if event.type in NAV_EVENTS:
            return {'PASS_THROUGH'}
        if event.type == 'MOUSEMOVE':
            self._update_preview(context, event)
            return {'RUNNING_MODAL'}
        if event.value != 'PRESS':
            return {'RUNNING_MODAL'}
        if event.type == 'LEFTMOUSE':
            loc, nrm = _mouse_surface_hit(context, event, self.region, self.rv3d, self.target)
            if loc is None:
                return {'RUNNING_MODAL'}
            if not self.points:
                self.points = [loc]
                self.normal = nrm
                return {'RUNNING_MODAL'}
            if self.shape == 'POLYGON':
                if len(self.points) >= 3 and (loc - self.points[0]).length < 0.02:
                    return self._finish(context)
                loc = loc - self.normal * ((loc - self.points[0]).dot(self.normal))
                if (loc - self.points[-1]).length > 1e-7:
                    self.points.append(loc)
                return {'RUNNING_MODAL'}
            self._update_preview(context, event)
            return self._finish(context)
        if event.type == 'RIGHTMOUSE' and self.shape == 'POLYGON':
            return self._finish(context)
        return {'RUNNING_MODAL'}


class CADP_OT_boolean(Operator):
    bl_idname = "cadp.boolean"
    bl_label = "Boolean Uygula"
    bl_description = "Aktif nesne hedef, seçili diğer nesneler kesici olur"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob and ob.type == 'MESH' and len(context.selected_objects) > 1

    def execute(self, context):
        p = context.scene.cadp
        to_object_mode(context)
        tgt = context.active_object
        others = [o for o in context.selected_objects if o is not tgt and o.type == 'MESH']
        if not others:
            self.report({'ERROR'}, "Hedefin yanında en az bir mesh seçili olmalı")
            return {'CANCELLED'}
        ensure_scale_applied(context, tgt)
        for o in others:
            try:
                apply_boolean(context, tgt, o, p.bool_op, p.bool_apply)
            except Exception as e:
                self.report({'ERROR'}, "%s ile boolean başarısız: %s" % (o.name, e))
                return {'CANCELLED'}
            if p.bool_apply and not p.bool_keep:
                mesh = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            else:
                stash_cutter(context, o)
        context.view_layer.objects.active = tgt
        tgt.select_set(True)
        return {'FINISHED'}


class CADP_OT_join_union(Operator):
    bl_idname = "cadp.join_union"
    bl_label = "Birleştir (Union + Temizlik)"
    bl_description = "Seçili nesneleri aktif nesnede temiz topolojiyle birleştirir"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob and ob.type == 'MESH' and len(context.selected_objects) > 1

    def execute(self, context):
        p = context.scene.cadp
        to_object_mode(context)
        tgt = context.active_object
        others = [o for o in context.selected_objects if o is not tgt and o.type == 'MESH']
        ensure_scale_applied(context, tgt)
        for o in others:
            try:
                apply_boolean(context, tgt, o, 'UNION', True)
            except Exception as e:
                self.report({'ERROR'}, "Birleştirme başarısız: %s" % e)
                return {'CANCELLED'}
            mesh = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        cleanup_mesh(tgt, max(p.clean_dist, 1e-6), 'KEEP', max(p.clean_dissolve, 0.5))
        context.view_layer.objects.active = tgt
        tgt.select_set(True)
        self.report({'INFO'}, "%d nesne birleştirildi" % len(others))
        return {'FINISHED'}


class CADP_OT_snap(Operator):
    bl_idname = "cadp.snap"
    bl_label = "Hizala / Yapıştır"
    bl_description = "Seçili nesneleri aktif nesneye göre hassas hizalar"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.active_object and len(context.selected_objects) > 1

    def execute(self, context):
        p = context.scene.cadp
        tgt = context.active_object
        tmn, tmx = world_bbox(tgt)
        axes = [i for i, f in enumerate((p.snap_x, p.snap_y, p.snap_z)) if f]
        if not axes:
            self.report({'ERROR'}, "En az bir eksen seç")
            return {'CANCELLED'}
        for ob in context.selected_objects:
            if ob is tgt:
                continue
            mmn, mmx = world_bbox(ob)
            delta = Vector((0, 0, 0))
            for ax in axes:
                if p.snap_mode == 'CENTER':
                    delta[ax] = (tmn[ax] + tmx[ax]) / 2 - (mmn[ax] + mmx[ax]) / 2
                elif p.snap_mode == 'FACE_POS':
                    delta[ax] = tmx[ax] - mmn[ax] + p.snap_gap
                elif p.snap_mode == 'FACE_NEG':
                    delta[ax] = tmn[ax] - mmx[ax] - p.snap_gap
                elif p.snap_mode == 'EDGE_MIN':
                    delta[ax] = tmn[ax] - mmn[ax]
                else:
                    delta[ax] = tmx[ax] - mmx[ax]
            ob.location += delta
        return {'FINISHED'}


class CADP_OT_cleanup(Operator):
    bl_idname = "cadp.cleanup"
    bl_label = "Mesh Temizle"
    bl_description = "Çift köşeleri birleştirir, bozuk geometriyi ve gereksiz kenarları temizler"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return any(o.type == 'MESH' for o in context.selected_objects) or \
            (context.active_object and context.active_object.type == 'MESH')

    def execute(self, context):
        p = context.scene.cadp
        was_edit = context.object and context.object.mode == 'EDIT'
        if was_edit:
            bpy.ops.object.mode_set(mode='OBJECT')
        objs = [o for o in context.selected_objects if o.type == 'MESH'] or [context.active_object]
        for o in objs:
            cleanup_mesh(o, p.clean_dist, p.clean_ngon, p.clean_dissolve)
        if was_edit:
            bpy.ops.object.mode_set(mode='EDIT')
        self.report({'INFO'}, "%d nesne temizlendi" % len(objs))
        return {'FINISHED'}


class CADP_OT_select_cutters(Operator):
    bl_idname = "cadp.select_cutters"
    bl_label = "Kesicileri Göster/Seç"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        coll = bpy.data.collections.get(CUTTER_COLL)
        if not coll or not coll.objects:
            self.report({'INFO'}, "Saklanan kesici yok")
            return {'CANCELLED'}
        for o in context.selected_objects:
            o.select_set(False)
        for o in coll.objects:
            try:
                o.select_set(True)
            except RuntimeError:
                pass
        return {'FINISHED'}


# --------------------------------------------------------------------------
# HUD (gpu)
# --------------------------------------------------------------------------
_handles = []


def _shader():
    for n in ('UNIFORM_COLOR', '3D_UNIFORM_COLOR'):
        try:
            return gpu.shader.from_builtin(n)
        except Exception:
            continue
    return None


def _hud_points(ob):
    mn, mx = local_bbox(ob)
    mw = ob.matrix_world
    ax = (mw @ Vector((mn.x, mn.y, mn.z)), mw @ Vector((mx.x, mn.y, mn.z)))
    ay = (mw @ Vector((mn.x, mn.y, mn.z)), mw @ Vector((mn.x, mx.y, mn.z)))
    az = (mw @ Vector((mn.x, mn.y, mn.z)), mw @ Vector((mn.x, mn.y, mx.z)))
    return mn, mx, mw, ax, ay, az


def draw_hud_3d():
    ctx = bpy.context
    if not hasattr(ctx.scene, "cadp") or not ctx.scene.cadp.show_hud:
        return
    ob = ctx.active_object
    if not ob or ob.type != 'MESH' or ob.name.startswith("CAD_Preview"):
        return
    sh = _shader()
    if sh is None:
        return
    mn, mx, mw, ax, ay, az = _hud_points(ob)
    corners = [mw @ Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    box_idx = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    box = []
    for a, b in box_idx:
        box += [corners[a], corners[b]]
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    sh.bind()
    sh.uniform_float("color", (0.3, 0.8, 1.0, 0.35))
    gpu.state.line_width_set(1.0)
    batch_for_shader(sh, 'LINES', {"pos": box}).draw(sh)
    gpu.state.line_width_set(4.0)
    for pts, col in ((ax, (1.0, 0.25, 0.3, 1.0)), (ay, (0.35, 0.9, 0.3, 1.0)), (az, (0.3, 0.55, 1.0, 1.0))):
        sh.uniform_float("color", col)
        batch_for_shader(sh, 'LINES', {"pos": list(pts)}).draw(sh)
    gpu.state.line_width_set(1.0)
    gpu.state.depth_test_set('NONE')
    gpu.state.blend_set('NONE')


def draw_hud_2d():
    ctx = bpy.context
    if not hasattr(ctx.scene, "cadp") or not ctx.scene.cadp.show_hud:
        return
    ob = ctx.active_object
    if not ob or ob.type != 'MESH' or ob.name.startswith("CAD_Preview"):
        return
    region, rv3d = ctx.region, ctx.region_data
    if region is None or rv3d is None:
        return
    mn, mx, mw, ax, ay, az = _hud_points(ob)
    size = mx - mn
    items = ((ax, "X", size.x, (1.0, 0.45, 0.5, 1.0)),
             (ay, "Y", size.y, (0.55, 1.0, 0.5, 1.0)),
             (az, "Z", size.z, (0.5, 0.7, 1.0, 1.0)))
    blf.size(0, 15.0)
    for pts, label, val, col in items:
        if val < 1e-9:
            continue
        mid = (pts[0] + pts[1]) / 2
        p2 = view3d_utils.location_3d_to_region_2d(region, rv3d, mid)
        if p2 is None:
            continue
        blf.color(0, *col)
        blf.position(0, p2.x + 8, p2.y + 8, 0)
        blf.draw(0, "%s  %s" % (label, fmt(ctx, val)))


# --------------------------------------------------------------------------
# Serbest çizim önizlemesi (gpu)
# --------------------------------------------------------------------------
def draw_sketch_3d():
    if not SK.active:
        return
    sh = _shader()
    if sh is None:
        return
    pts = list(SK.pts)
    cur = SK.cur
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    sh.bind()
    segs = []
    for a, b in zip(pts, pts[1:]):
        segs += [a, b]
    gpu.state.line_width_set(3.0)
    if segs:
        sh.uniform_float("color", (1.0, 0.72, 0.15, 1.0))
        batch_for_shader(sh, 'LINES', {"pos": segs}).draw(sh)
    if pts and cur is not None:
        gpu.state.line_width_set(2.0)
        col = (0.35, 1.0, 0.5, 1.0) if SK.near_first else (0.3, 0.85, 1.0, 0.9)
        sh.uniform_float("color", col)
        batch_for_shader(sh, 'LINES', {"pos": [pts[-1], cur]}).draw(sh)
    try:
        gpu.state.point_size_set(9.0)
    except Exception:
        pass
    if pts:
        sh.uniform_float("color", (1.0, 1.0, 1.0, 1.0))
        batch_for_shader(sh, 'POINTS', {"pos": pts}).draw(sh)
        sh.uniform_float("color", (0.35, 1.0, 0.5, 1.0))
        batch_for_shader(sh, 'POINTS', {"pos": [pts[0]]}).draw(sh)
    if cur is not None:
        sh.uniform_float("color", (0.3, 0.85, 1.0, 1.0))
        batch_for_shader(sh, 'POINTS', {"pos": [cur]}).draw(sh)
    gpu.state.line_width_set(1.0)
    gpu.state.depth_test_set('NONE')
    gpu.state.blend_set('NONE')


def draw_sketch_2d():
    if not SK.active:
        return
    ctx = bpy.context
    region, rv3d = ctx.region, ctx.region_data
    if region is None or rv3d is None:
        return
    pts = list(SK.pts)
    blf.size(0, 14.0)

    def put(co, text, col, dx=10, dy=10):
        p2 = view3d_utils.location_3d_to_region_2d(region, rv3d, co)
        if p2 is None:
            return
        blf.color(0, *col)
        blf.position(0, p2.x + dx, p2.y + dy, 0)
        blf.draw(0, text)

    for a, b in zip(pts, pts[1:]):
        put((a + b) / 2, fmt(ctx, (b - a).length), (1.0, 0.8, 0.3, 1.0))
    cur = SK.cur
    if cur is None:
        return
    if pts:
        u, v, _n = plane_axes(SK.plane)
        d = cur - pts[-1]
        a = math.degrees(math.atan2(d.dot(v), d.dot(u))) % 360.0
        txt = "%s   %g°" % (fmt(ctx, d.length), round(a, 1))
        if SK.typed:
            txt += "   [%s]" % SK.typed
        if SK.near_first:
            txt = "Kapat · " + txt
        put(cur, txt, (0.4, 0.9, 1.0, 1.0), 14, 14)
    else:
        put(cur, "Başlangıç", (0.4, 0.9, 1.0, 1.0), 14, 14)


# --------------------------------------------------------------------------
# Arayüz
# --------------------------------------------------------------------------
class CADP_PT_base:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "CAD Precision"


class CADP_PT_main(CADP_PT_base, Panel):
    bl_label = "CAD Precision"
    bl_idname = "CADP_PT_main"

    def draw_header(self, context):
        self.layout.label(text="", icon='MOD_BUILD')

    def draw(self, context):
        layout = self.layout
        box = layout.box()
        box.label(text="Birim", icon='DRIVER_DISTANCE')
        cur = current_unit_key(context.scene)
        row = box.row(align=True)
        for key, spec in UNIT_PRESETS.items():
            op = row.operator("cadp.set_units", text=spec[3], depress=(key == cur))
            op.unit = key
        if cur is None:
            us = context.scene.unit_settings
            if us.system == 'NONE':
                box.label(text="Birimsiz (Blender birimi)", icon='INFO')
            else:
                box.label(text="Özel birim: %s (ölçek %g)" % (us.length_unit.title(), us.scale_length),
                          icon='INFO')
        ob = context.active_object
        if ob and ob.type == 'MESH' and not ob.name.startswith("CAD_Preview"):
            b2 = layout.box()
            b2.label(text=ob.name, icon='OBJECT_DATA')
            col = b2.column(align=True)
            d = ob.dimensions
            col.label(text="X  " + fmt(context, d.x), icon='COLORSET_01_VEC')
            col.label(text="Y  " + fmt(context, d.y), icon='COLORSET_03_VEC')
            col.label(text="Z  " + fmt(context, d.z), icon='COLORSET_04_VEC')


class CADP_PT_create(CADP_PT_base, Panel):
    bl_label = "Temel Şekiller"
    bl_idname = "CADP_PT_create"
    bl_parent_id = "CADP_PT_main"

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_05')

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        p = context.scene.cadp
        row = layout.row(align=True)
        row.scale_y = 1.6
        row.prop(p, "shape_type", expand=True, icon_only=True)
        layout.label(text=p.bl_rna.properties['shape_type'].enum_items[p.shape_type].name)
        col = layout.column(align=True)
        s = p.shape_type
        if s in {'RECT', 'ELLIPSE'}:
            col.prop(p, "width")
            col.prop(p, "length")
        elif s == 'SQUARE':
            col.prop(p, "width", text="Kenar")
        else:
            col.prop(p, "radius")
        if s == 'POLYGON':
            col.prop(p, "sides")
        if s in {'CIRCLE', 'ELLIPSE'}:
            col.prop(p, "segments")
        layout.prop(p, "thickness")
        box = layout.box()
        box.prop(p, "align_to", expand=True)
        box.prop(p, "align", expand=True)
        r = layout.row()
        r.scale_y = 1.6
        n = array_count(p)
        r.operator("cadp.create_shape",
                   text=("Oluştur (%d adet)" % n) if n > 1 else "Şekli Oluştur", icon='ADD')


class CADP_PT_array(CADP_PT_base, Panel):
    bl_label = "Çoğaltma & Dizi"
    bl_idname = "CADP_PT_array"
    bl_parent_id = "CADP_PT_main"

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_03')

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        p = context.scene.cadp
        row = layout.row(align=True)
        row.scale_y = 1.4
        row.prop(p, "arr_mode", expand=True)
        m = p.arr_mode
        if m == 'NONE':
            layout.label(text="Tek nesne oluşturulur", icon='INFO')
            return

        lbl = "Mesafe" if p.arr_pitch else "Boşluk"
        box = layout.box()
        if m == 'GRID':
            col = box.column(align=True)
            col.prop(p, "arr_count_x")
            col.prop(p, "arr_count_y")
            col.prop(p, "arr_count_z")
            col = box.column(align=True)
            if p.arr_count_x > 1:
                col.prop(p, "arr_gap_x", text=lbl + " X")
            if p.arr_count_y > 1:
                col.prop(p, "arr_gap_y", text=lbl + " Y")
            if p.arr_count_z > 1:
                col.prop(p, "arr_gap_z", text=lbl + " Z")
        elif m == 'LINEAR':
            box.prop(p, "arr_lin_axis", expand=True)
            box.prop(p, "arr_lin_count")
            box.prop(p, "arr_lin_gap", text=lbl)
        else:
            box.label(text="Merkez: referans noktası (imleç / aktif nesne)", icon='PIVOT_CURSOR')
            box.prop(p, "arr_circ_axis", expand=True)
            col = box.column(align=True)
            col.prop(p, "arr_circ_count")
            col.prop(p, "arr_circ_radius")
            col.prop(p, "arr_circ_angle")
            col.prop(p, "arr_circ_start")
            box.prop(p, "arr_circ_rotate")

        if m != 'CIRCULAR':
            layout.prop(p, "arr_pitch")
            layout.prop(p, "arr_center")
        layout.prop(p, "arr_linked")
        layout.prop(p, "arr_group")

        n = array_count(p)
        r = layout.row()
        r.alert = n > MAX_ARRAY
        r.label(text="Toplam: %d nesne" % n, icon='ERROR' if n > MAX_ARRAY else 'OUTLINER_OB_GROUP_INSTANCE')
        layout.label(text="Üstteki 'Oluştur' düğmesi diziyi üretir", icon='INFO')
        r = layout.row()
        r.scale_y = 1.3
        r.operator("cadp.duplicate_array", icon='DUPLICATE')


class CADP_PT_draw(CADP_PT_base, Panel):
    bl_label = "Serbest Çizim"
    bl_idname = "CADP_PT_draw"
    bl_parent_id = "CADP_PT_main"

    def draw_header(self, context):
        self.layout.label(text="", icon='CURVE_PATH')

    def draw(self, context):
        layout = self.layout
        p = context.scene.cadp

        r = layout.row()
        r.scale_y = 1.8
        if SK.active:
            r.alert = True
            r.label(text="Çizim açık · Esc: iptal", icon='INFO')
        else:
            r.operator("cadp.draw_modal", icon='CURVE_PATH')

        col = layout.column(align=True)
        col.use_property_split = False
        col.label(text="Düzlem")
        col.prop(p, "draw_plane", expand=True)

        col = layout.column(align=True)
        col.use_property_split = False
        col.label(text="Açı kilidi  (çizerken O)")
        col.prop(p, "draw_angle_snap", expand=True)

        row = layout.row(align=True)
        row.prop(p, "draw_grid", text="Izgaraya yakala")
        row.prop(p, "draw_grid_auto", text="Birimle eşleştir")
        sub = layout.row(align=True)
        sub.enabled = p.draw_grid and not p.draw_grid_auto
        sub.prop(p, "draw_step", text="Özel ızgara aralığı")
        if p.draw_grid_auto:
            layout.label(text="Otomatik aralık: 1 %s" % context.scene.unit_settings.length_unit.lower().replace('_', ' '), icon='GRID')

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(p, "draw_height", text="Yükseklik")

        box = layout.box()
        col = box.column(align=True)
        col.label(text="Tek nokta → Vertex", icon='VERTEXSEL')
        col.label(text="Bir kenar → Edge", icon='EDGESEL')
        col.label(text="Kapalı alan → Face", icon='FACESEL')
        col = layout.column(align=True)
        col.label(text="Sol tık: nokta   Sağ tık: bitir")
        col.label(text="Sayı + Enter: ölçü   C: kapat")


class CADP_PT_modify(CADP_PT_base, Panel):
    bl_label = "Düzenle & Fillet"
    bl_idname = "CADP_PT_modify"
    bl_parent_id = "CADP_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_04')

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        p = context.scene.cadp
        layout.prop(p, "fillet_mode", expand=True)
        col = layout.column(align=True)
        col.prop(p, "fillet_radius", text="Yarıçap" if p.fillet_mode == 'FILLET' else "Mesafe")
        if p.fillet_mode == 'FILLET':
            col.prop(p, "fillet_segments")
        layout.prop(p, "fillet_target")
        layout.prop(p, "fillet_nondestructive")
        r = layout.row()
        r.scale_y = 1.5
        r.operator("cadp.fillet", icon='MOD_BEVEL')
        layout.operator("cadp.apply_modifiers", icon='CHECKMARK')


class CADP_PT_holes(CADP_PT_base, Panel):
    bl_label = "Kesim & Delikler"
    bl_idname = "CADP_PT_holes"
    bl_parent_id = "CADP_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_01')

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        p = context.scene.cadp
        row = layout.row(align=True)
        row.scale_y = 1.4
        row.prop(p, "hole_shape", expand=True, icon_only=True)
        layout.label(text=p.bl_rna.properties['hole_shape'].enum_items[p.hole_shape].name)
        col = layout.column(align=True)
        if p.hole_shape == 'RECT':
            col.prop(p, "hole_w")
            col.prop(p, "hole_l")
        elif p.hole_shape == 'SQUARE':
            col.prop(p, "hole_w", text="Kenar")
        else:
            col.prop(p, "hole_diameter")
            if p.hole_shape == 'POLYGON':
                col.prop(p, "hole_sides")
            else:
                col.prop(p, "hole_segments")
        box = layout.box()
        box.label(text="Konum", icon='ORIENTATION_CURSOR')
        box.prop(p, "hole_face")
        box.prop(p, "hole_origin")
        c = box.column(align=True)
        c.prop(p, "hole_x")
        c.prop(p, "hole_y")
        box2 = layout.box()
        box2.label(text="Derinlik", icon='SORT_DESC')
        box2.prop(p, "hole_through")
        if not p.hole_through:
            box2.prop(p, "hole_depth")
        box3 = layout.box()
        box3.label(text="Dağılım", icon='MOD_ARRAY')
        r3 = box3.row(align=True)
        r3.scale_y = 1.4
        r3.prop(p, "hole_pat", expand=True, icon_only=True)
        pm = p.hole_pat
        box3.label(text=p.bl_rna.properties['hole_pat'].enum_items[pm].name)
        c = box3.column(align=True)
        if pm in {'GRID', 'STAGGER'}:
            c.prop(p, "hole_count_x")
            c.prop(p, "hole_count_y")
            if p.hole_count_x > 1:
                c.prop(p, "hole_spacing_x")
            if p.hole_count_y > 1:
                c.prop(p, "hole_spacing_y")
            box3.label(text="İlk delik = X/Y ofset", icon='INFO')
        elif pm == 'LINEAR':
            c.prop(p, "hole_lin_count")
            c.prop(p, "hole_lin_spacing")
            c.prop(p, "hole_lin_angle")
            box3.label(text="İlk delik = X/Y ofset", icon='INFO')
        elif pm == 'CIRCULAR':
            c.prop(p, "hole_circ_count")
            c.prop(p, "hole_circ_radius")
            c.prop(p, "hole_circ_span")
            c.prop(p, "hole_circ_start")
            box3.prop(p, "hole_rotate")
            box3.label(text="Çember merkezi = X/Y ofset", icon='INFO')
        elif pm == 'FRAME':
            c.prop(p, "hole_frame_w")
            c.prop(p, "hole_frame_l")
            c.prop(p, "hole_count_x", text="Adet (genişlik)")
            c.prop(p, "hole_count_y", text="Adet (uzunluk)")
            box3.label(text="Çerçeve merkezi = X/Y ofset", icon='INFO')
        hn = hole_pat_count(p)
        rr = box3.row()
        rr.alert = hn > MAX_HOLES
        rr.label(text="Toplam: %d delik" % hn,
                 icon='ERROR' if hn > MAX_HOLES else 'OUTLINER_OB_GROUP_INSTANCE')
        layout.separator()
        draw_box = layout.box()
        draw_box.label(text="Fareyle Nesne Üzerinde Çiz", icon='GREASEPENCIL')
        draw_box.label(text="Şekli seç, nesne yüzeyinde sürükle veya köşeleri tıkla")
        draw_box.operator("cadp.draw_hole", text="Fareyle Delik Çiz", icon='CURSOR')
        layout.prop(p, "live_preview")
        r = layout.row(align=True)
        r.operator("cadp.hole_preview", icon='HIDE_OFF')
        r.operator("cadp.hole_clear", text="", icon='X')
        layout.prop(p, "hole_apply")
        if p.hole_apply:
            layout.prop(p, "hole_keep")
        r = layout.row()
        r.scale_y = 1.6
        r.alert = True
        r.operator("cadp.hole_cut", icon='MOD_BOOLEAN')


class CADP_PT_assembly(CADP_PT_base, Panel):
    bl_label = "Montaj & Boolean"
    bl_idname = "CADP_PT_assembly"
    bl_parent_id = "CADP_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_02')

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        p = context.scene.cadp
        box = layout.box()
        box.label(text="Boolean (aktif = hedef)", icon='MOD_BOOLEAN')
        row = box.row(align=True)
        row.scale_y = 1.4
        row.prop(p, "bool_op", expand=True)
        box.prop(p, "bool_apply")
        if p.bool_apply:
            box.prop(p, "bool_keep")
        box.operator("cadp.boolean", icon='CHECKMARK')
        box.operator("cadp.join_union", icon='AUTOMERGE_ON')
        box.operator("cadp.select_cutters", icon='RESTRICT_SELECT_OFF')

        box = layout.box()
        box.label(text="Hassas Hizalama (aktif = hedef)", icon='SNAP_ON')
        row = box.row(align=True)
        row.prop(p, "snap_x", toggle=True)
        row.prop(p, "snap_y", toggle=True)
        row.prop(p, "snap_z", toggle=True)
        box.prop(p, "snap_mode")
        if p.snap_mode in {'FACE_POS', 'FACE_NEG'}:
            box.prop(p, "snap_gap")
        r = box.row()
        r.scale_y = 1.4
        r.operator("cadp.snap", icon='SNAP_FACE_CENTER')


class CADP_PT_tools(CADP_PT_base, Panel):
    bl_label = "Araçlar & HUD"
    bl_idname = "CADP_PT_tools"
    bl_parent_id = "CADP_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon='COLLECTION_COLOR_06')

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        p = context.scene.cadp
        layout.prop(p, "show_hud", icon='DRIVER_DISTANCE')
        box = layout.box()
        box.label(text="Mesh Temizleme", icon='BRUSH_DATA')
        box.prop(p, "clean_dist")
        box.prop(p, "clean_dissolve")
        box.prop(p, "clean_ngon")
        box.operator("cadp.cleanup", icon='SHADERFX')


# --------------------------------------------------------------------------
classes = (
    CADP_Props,
    CADP_OT_set_units, CADP_OT_create_shape, CADP_OT_duplicate_array,
    CADP_OT_draw_modal,
    CADP_OT_fillet, CADP_OT_apply_modifiers,
    CADP_OT_hole_preview, CADP_OT_hole_clear, CADP_OT_hole_cut, CADP_OT_draw_hole,
    CADP_OT_boolean, CADP_OT_join_union, CADP_OT_snap, CADP_OT_cleanup,
    CADP_OT_select_cutters,
    CADP_PT_main, CADP_PT_create, CADP_PT_array, CADP_PT_draw, CADP_PT_modify, CADP_PT_holes,
    CADP_PT_assembly, CADP_PT_tools,
)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.cadp = PointerProperty(type=CADP_Props)
    if not bpy.app.timers.is_registered(_unit_timer):
        bpy.app.timers.register(_unit_timer, first_interval=0.5, persistent=True)
    _handles.append(bpy.types.SpaceView3D.draw_handler_add(draw_hud_3d, (), 'WINDOW', 'POST_VIEW'))
    _handles.append(bpy.types.SpaceView3D.draw_handler_add(draw_hud_2d, (), 'WINDOW', 'POST_PIXEL'))
    _handles.append(bpy.types.SpaceView3D.draw_handler_add(draw_sketch_3d, (), 'WINDOW', 'POST_VIEW'))
    _handles.append(bpy.types.SpaceView3D.draw_handler_add(draw_sketch_2d, (), 'WINDOW', 'POST_PIXEL'))


def unregister():
    SK.active = False
    if bpy.app.timers.is_registered(_unit_timer):
        bpy.app.timers.unregister(_unit_timer)
    for h in _handles:
        bpy.types.SpaceView3D.draw_handler_remove(h, 'WINDOW')
    _handles.clear()
    del bpy.types.Scene.cadp
    for c in reversed(classes):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()