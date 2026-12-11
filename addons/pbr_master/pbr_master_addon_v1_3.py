# -*- coding: utf-8 -*-
bl_info = {
    "name": "PBR Master - Texture & Material Suite",
    "author": "Perplexity AI",
    "version": (1, 3, 0),
    "blender": (3, 0, 0),
    "location": "3D Viewport > Sidebar (N) > PBR Master",
    "description": "UV olusturma, texture atama, firca ile boyama, PBR ayarlari, coklu PNG atama, HDR import ve web'den PBR indirme",
    "category": "Material",
}

import bpy
import os
import glob
import math
import urllib.request
import urllib.parse
import zipfile
import json
import tempfile
import shutil
import webbrowser
from bpy_extras.io_utils import ImportHelper

# ------------------------------------------------------------------
# Yardimci fonksiyonlar
# ------------------------------------------------------------------

def get_active_object(context):
    obj = context.active_object
    if obj is None or obj.type != 'MESH':
        return None
    return obj


def set_mode(mode):
    """Guvvenli mod gecisi. Basariliysa True doner."""
    try:
        bpy.ops.object.mode_set(mode=mode)
        return True
    except RuntimeError:
        return False


def ensure_material(obj, name="PBR_Material"):
    """Nesneye material yoksa olusturur ve atar.
    Bos material slotu (None) durumunu da duzeltir."""
    mat = None
    if len(obj.data.materials) > 0:
        mat = obj.data.materials[0]
    if mat is None:
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = bpy.data.materials.new(name)
        if len(obj.data.materials) > 0:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    mat.use_nodes = True
    if mat.node_tree is None:
        mat.use_nodes = True
    return mat


def get_bsdf(mat):
    for node in mat.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            return node
    bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    out = None
    for n in mat.node_tree.nodes:
        if n.type == 'OUTPUT_MATERIAL':
            out = n
            break
    if out is None:
        out = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return bsdf


def load_image(path):
    img = bpy.data.images.get(os.path.basename(path))
    if img is None or img.filepath != bpy.path.abspath(path):
        try:
            img = bpy.data.images.load(path, check_existing=True)
        except RuntimeError:
            return None
    return img


def set_image_colorspace(img, non_color):
    if img is None:
        return
    try:
        img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    except TypeError:
        pass  # bazi gorsellerde colorspace degistirilemez


def new_texture_node(mat, img, name, non_color=False):
    if non_color:
        set_image_colorspace(img, True)
    nt = mat.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.name = name
    tex.label = name
    return tex


# Blender 3.x / 4.x soket adi farklarini yutan yardimci
def input_socket(node, *names):
    for n in names:
        s = node.inputs.get(n)
        if s is not None:
            return s
    return None


def link_texture_to_bsdf(nt, tex, bsdf, role):
    """Role gore texture cikisini dogru Principled soketine baglar."""
    if role == 'NORMAL':
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(tex.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
        return
    socket_map = {
        'BASE_COLOR': ('Base Color',),
        'ROUGHNESS': ('Roughness',),
        'METALLIC': ('Metallic',),
        'DISPLACEMENT': ('Displacement',),
        'SPECULAR': ('Specular', 'Specular IOR Level'),
        'EMISSION': ('Emission', 'Emission Color'),
        'ALPHA': ('Alpha',),
    }
    for sname in socket_map.get(role, ()):
        sock = bsdf.inputs.get(sname)
        if sock is not None:
            nt.links.new(tex.outputs['Color'], sock)
            return


def build_pbr_material(mat, tex_paths, use_ao=True):
    """Verilen dosya listesinden temiz bir PBR material kurar.
    (base_color_tex, ao_tex, count) dondurur."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.location = (200, 0)
    out.location = (500, 0)

    base_tex = None
    ao_tex = None
    count = 0
    y = 300
    for path in tex_paths:
        if not os.path.isfile(path):
            continue
        role = classify_texture(path)
        img = load_image(path)
        if img is None:
            continue
        non_color = role not in ('BASE_COLOR', 'EMISSION')
        tex = new_texture_node(mat, img, role.title(), non_color)
        tex.location = (-600, y)
        y -= 250

        if role == 'AO':
            ao_tex = tex
        else:
            link_texture_to_bsdf(nt, tex, bsdf, role)
            if role == 'BASE_COLOR':
                base_tex = tex
        count += 1

    # AO'yu Base Color uzerine MULTIPLY olarak karistir
    if ao_tex is not None and use_ao and base_tex is not None:
        sock = input_socket(bsdf, 'Base Color')
        if sock is not None:
            for l in list(nt.links):
                if l.to_socket == sock:
                    nt.links.remove(l)
            mix = nt.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Fac'].default_value = 1.0
            mix.location = (-250, 300)
            nt.links.new(base_tex.outputs['Color'], mix.inputs['Color1'])
            nt.links.new(ao_tex.outputs['Color'], mix.inputs['Color2'])
            nt.links.new(mix.outputs['Color'], sock)
    return base_tex, ao_tex, count


# ------------------------------------------------------------------
# 1) UV Olusturma
# ------------------------------------------------------------------

class PBRMASTER_OT_add_uv(bpy.types.Operator):
    """Secili nesneye Smart UV Project ile UV map ekler"""
    bl_idname = "pbrmaster.add_uv"
    bl_label = "UV Ekle (Smart UV Project)"
    bl_options = {'REGISTER', 'UNDO'}

    angle_limit: bpy.props.FloatProperty(name="Aci Limiti (derece)", default=66.0, min=1.0, max=89.0)
    margin: bpy.props.FloatProperty(name="Kenar Boslugu", default=0.02, min=0.0, max=0.5)

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}
        if not set_mode('OBJECT'):
            self.report({'ERROR'}, "Mod degistirilemedi!")
            return {'CANCELLED'}
        if not set_mode('EDIT'):
            self.report({'ERROR'}, "Edit moduna gecilemedi!")
            return {'CANCELLED'}
        bpy.ops.mesh.select_all(action='SELECT')
        # DIKKAT: Python API'de angle_limit RADYAN birimlidir (UI'da derece gorunur)
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(self.angle_limit),
            island_margin=self.margin)
        set_mode('OBJECT')
        self.report({'INFO'}, "%s icin UV olusturuldu" % obj.name)
        return {'FINISHED'}


class PBRMASTER_OT_add_simple_uv(bpy.types.Operator):
    """Texture Paint icin hizli Simple UV ekler"""
    bl_idname = "pbrmaster.add_simple_uv"
    bl_label = "Hizli UV Ekle (Simple)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}
        if not set_mode('OBJECT'):
            self.report({'ERROR'}, "Mod degistirilemedi!")
            return {'CANCELLED'}
        try:
            bpy.ops.paint.add_simple_uvs()
        except RuntimeError as e:
            self.report({'ERROR'}, "Simple UV eklenemedi: %s" % e)
            return {'CANCELLED'}
        self.report({'INFO'}, "Simple UV eklendi")
        return {'FINISHED'}


# ------------------------------------------------------------------
# 2) Tek Texture Atama
# ------------------------------------------------------------------

class PBRMASTER_OT_assign_texture(ImportHelper, bpy.types.Operator):
    """Nesneye tek bir PNG/JPG texture atar"""
    bl_idname = "pbrmaster.assign_texture"
    bl_label = "Texture Ata"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ".png"
    filter_glob: bpy.props.StringProperty(default="*.png;*.jpg;*.jpeg;*.bmp;*.tga;*.exr", options={'HIDDEN'})

    target: bpy.props.EnumProperty(
        name="Hedef Kanal",
        items=[
            ('BASE_COLOR', "Base Color", "Temel renk"),
            ('ROUGHNESS', "Roughness", "Puruzluluk"),
            ('METALLIC', "Metallic", "Metalik"),
            ('NORMAL', "Normal", "Normal map"),
            ('DISPLACEMENT', "Displacement", "Yukselik/Displacement"),
            ('SPECULAR', "Specular", "Specular"),
            ('EMISSION', "Emission", "Isima"),
            ('ALPHA', "Alpha", "Saydamlik"),
        ],
        default='BASE_COLOR')

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}
        mat = ensure_material(obj)
        bsdf = get_bsdf(mat)
        nt = mat.node_tree
        img = load_image(self.filepath)
        if img is None:
            self.report({'ERROR'}, "Gorsel yuklenemedi!")
            return {'CANCELLED'}
        non_color = self.target in {'ROUGHNESS', 'METALLIC', 'NORMAL', 'DISPLACEMENT', 'SPECULAR', 'ALPHA'}
        tex = new_texture_node(mat, img, self.target.title(), non_color)
        tex.location = (-400, 300)
        link_texture_to_bsdf(nt, tex, bsdf, self.target)
        self.report({'INFO'}, "%s kanalina texture atandi" % self.target)
        return {'FINISHED'}


# ------------------------------------------------------------------
# 3) Coklu PNG setini tek nesneye atama (PBR set)
# ------------------------------------------------------------------

PBR_KEYWORDS = {
    'BASE_COLOR': ['basecolor', 'base_color', 'albedo', 'diffuse', 'diff', 'col', 'color'],
    'ROUGHNESS': ['roughness', 'rough', 'gloss', 'glossiness'],
    'METALLIC': ['metallic', 'metal', 'metalness'],
    'NORMAL': ['normal', 'nrm', 'nor'],
    'DISPLACEMENT': ['displacement', 'disp', 'height', 'bump'],
    'SPECULAR': ['specular', 'spec'],
    'EMISSION': ['emission', 'emissive', 'emit'],
    'ALPHA': ['alpha', 'opacity'],
    'AO': ['ambientocclusion', 'ambient_occlusion', '_ao', 'ao'],
}


def classify_texture(filename):
    base = os.path.basename(filename).lower()
    for role, keys in PBR_KEYWORDS.items():
        for k in keys:
            if k in base:
                return role
    return 'BASE_COLOR'


class PBRMASTER_OT_assign_pbr_set(ImportHelper, bpy.types.Operator):
    """Bir klasordeki tum PBR PNG'lerini (BaseColor, Roughness, Normal...) tek nesneye atar"""
    bl_idname = "pbrmaster.assign_pbr_set"
    bl_label = "PBR Set Ata (Coklu PNG)"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ""
    filter_glob: bpy.props.StringProperty(default="*", options={'HIDDEN'})
    directory: bpy.props.StringProperty(subtype='DIR_PATH')
    files: bpy.props.CollectionProperty(type=bpy.types.OperatorFileListElement)

    use_ao: bpy.props.BoolProperty(name="AO'yu Mix olarak ekle", default=True)
    create_material_name: bpy.props.StringProperty(name="Material Adi", default="")

    def draw(self, context):
        layout = self.layout
        layout.label(text="PBR set dosyalarini sec (tumunu sec):")
        layout.prop(self, "use_ao")
        layout.prop(self, "create_material_name")

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}

        paths = []
        for f in self.files:
            paths.append(os.path.join(self.directory, f.name))
        if not paths:
            for ext in ('*.png', '*.jpg', '*.jpeg', '*.tga', '*.bmp'):
                paths.extend(glob.glob(os.path.join(self.directory, ext)))

        if not paths:
            self.report({'ERROR'}, "Texture dosyasi bulunamadi!")
            return {'CANCELLED'}

        mat_name = self.create_material_name or (obj.name + "_PBR")
        mat = bpy.data.materials.get(mat_name)
        if mat is None:
            mat = bpy.data.materials.new(mat_name)
        base_tex, ao_tex, count = build_pbr_material(mat, paths, self.use_ao)

        obj.data.materials.clear()
        obj.data.materials.append(mat)

        self.report({'INFO'}, "%d kanal atandi (%s)" % (count, mat_name))
        return {'FINISHED'}


# ------------------------------------------------------------------
# 4) Texture Paint moduna gec ve firca olustur
# ------------------------------------------------------------------

class PBRMASTER_OT_start_painting(bpy.types.Operator):
    """Texture Paint moduna gecer ve boyanabilir slot olusturur"""
    bl_idname = "pbrmaster.start_painting"
    bl_label = "Boyamaya Basla (Texture Paint)"
    bl_options = {'REGISTER', 'UNDO'}

    slot_type: bpy.props.EnumProperty(
        name="Slot Tipi",
        items=[('BASE_COLOR', "Base Color", ""), ('ROUGHNESS', "Roughness", ""),
               ('METALLIC', "Metallic", ""), ('EMISSION', "Emission", "")],
        default='BASE_COLOR')
    width: bpy.props.IntProperty(name="Genislik", default=1024, min=64, max=8192)
    height: bpy.props.IntProperty(name="Yukseklik", default=1024, min=64, max=8192)
    color: bpy.props.FloatVectorProperty(name="Baslangic Rengi", subtype='COLOR', size=4,
                                         min=0.0, max=1.0, default=(0.8, 0.8, 0.8, 1.0))

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}
        if not obj.data.uv_layers:
            if not set_mode('OBJECT'):
                self.report({'ERROR'}, "Mod degistirilemedi!")
                return {'CANCELLED'}
            try:
                bpy.ops.paint.add_simple_uvs()
            except RuntimeError:
                self.report({'ERROR'}, "UV olusturulamadi, once manuel UV ekleyin!")
                return {'CANCELLED'}
        ensure_material(obj)
        if not set_mode('TEXTURE_PAINT'):
            self.report({'ERROR'}, "Texture Paint moduna gecilemedi!")
            return {'CANCELLED'}
        try:
            bpy.ops.paint.add_texture_paint_slot(
                type=self.slot_type, slot_type='IMAGE', name=self.slot_type.title(),
                width=self.width, height=self.height, color=self.color, alpha=True)
        except (RuntimeError, TypeError):
            self.report({'WARNING'}, "Slot olusturulamadi, mevcut slot kullanilacak")
        self.report({'INFO'}, "Texture Paint moduna gecildi")
        return {'FINISHED'}


class PBRMASTER_OT_brush_settings(bpy.types.Operator):
    """Aktif fircanin ayarlarini duzenler"""
    bl_idname = "pbrmaster.brush_settings"
    bl_label = "Firca Ayarlarini Uygula"
    bl_options = {'REGISTER', 'UNDO'}

    size: bpy.props.IntProperty(name="Boyut", default=50, min=1, max=500)
    strength: bpy.props.FloatProperty(name="Guc", default=1.0, min=0.0, max=1.0)
    color: bpy.props.FloatVectorProperty(name="Renk", subtype='COLOR', size=3, min=0.0, max=1.0,
                                         default=(0.8, 0.1, 0.1))

    def execute(self, context):
        if context.tool_settings.image_paint is None:
            self.report({'ERROR'}, "Texture Paint araci aktif degil!")
            return {'CANCELLED'}
        brush = context.tool_settings.image_paint.brush
        if brush is None:
            self.report({'ERROR'}, "Aktif firca yok!")
            return {'CANCELLED'}
        brush.size = self.size
        brush.strength = self.strength
        brush.color = self.color
        self.report({'INFO'}, "Firca ayarlari uygulandi")
        return {'FINISHED'}


# ------------------------------------------------------------------
# 5) PBR ayarlarini duzenle (Principled BSDF parametreleri)
# ------------------------------------------------------------------

class PBRMASTER_OT_edit_pbr(bpy.types.Operator):
    """Aktif nesnenin PBR (Principled BSDF) ayarlarini duzenler"""
    bl_idname = "pbrmaster.edit_pbr"
    bl_label = "PBR Ayarlarini Uygula"
    bl_options = {'REGISTER', 'UNDO'}

    metallic: bpy.props.FloatProperty(name="Metallic", default=0.0, min=0.0, max=1.0)
    roughness: bpy.props.FloatProperty(name="Roughness", default=0.5, min=0.0, max=1.0)
    specular: bpy.props.FloatProperty(name="Specular", default=0.5, min=0.0, max=1.0)
    ior: bpy.props.FloatProperty(name="IOR", default=1.45, min=1.0, max=3.0)
    emission_strength: bpy.props.FloatProperty(name="Emission Gucu", default=0.0, min=0.0, max=100.0)
    alpha: bpy.props.FloatProperty(name="Alpha", default=1.0, min=0.0, max=1.0)
    normal_strength: bpy.props.FloatProperty(name="Normal Gucu", default=1.0, min=0.0, max=5.0)

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None or not obj.data.materials or obj.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        mat = obj.data.materials[0]
        bsdf = get_bsdf(mat)
        nt = mat.node_tree

        def set_val(socket_names, value):
            sock = input_socket(bsdf, *socket_names)
            if sock is None:
                return
            linked = any(l.to_socket == sock for l in nt.links)
            if not linked:
                sock.default_value = value

        set_val(('Metallic',), self.metallic)
        set_val(('Roughness',), self.roughness)
        set_val(('IOR',), self.ior)
        set_val(('Alpha',), self.alpha)
        set_val(('Specular', 'Specular IOR Level'), self.specular)
        set_val(('Emission Strength',), self.emission_strength)

        for n in nt.nodes:
            if n.type == 'NORMAL_MAP':
                n.inputs['Strength'].default_value = self.normal_strength
        self.report({'INFO'}, "PBR ayarlari uygulandi")
        return {'FINISHED'}


# ------------------------------------------------------------------
# 6) HDR / PBR dosyalarini sahneye ekleme
# ------------------------------------------------------------------

class PBRMASTER_OT_import_hdr(ImportHelper, bpy.types.Operator):
    """HDR dosyasini dunya ortam isi olarak sahneye ekler"""
    bl_idname = "pbrmaster.import_hdr"
    bl_label = "HDR'yi Sahneye Ekle (Environment)"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ".hdr"
    filter_glob: bpy.props.StringProperty(default="*.hdr;*.exr", options={'HIDDEN'})

    strength: bpy.props.FloatProperty(name="Isidat Gucu", default=1.0, min=0.0, max=100.0)
    rotation: bpy.props.FloatProperty(name="Z Dondurme (radyan)", default=0.0)

    def execute(self, context):
        img = load_image(self.filepath)
        if img is None:
            self.report({'ERROR'}, "HDR yuklenemedi!")
            return {'CANCELLED'}
        set_image_colorspace(img, False)
        world = context.scene.world
        if world is None:
            world = bpy.data.worlds.new("PBR_World")
            context.scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputWorld')
        bg = nt.nodes.new('ShaderNodeBackground')
        env = nt.nodes.new('ShaderNodeTexEnvironment')
        env.image = img
        mapping = nt.nodes.new('ShaderNodeMapping')
        coord = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(coord.outputs['Generated'], mapping.inputs['Vector'])
        nt.links.new(mapping.outputs['Vector'], env.inputs['Vector'])
        nt.links.new(env.outputs['Color'], bg.inputs['Color'])
        nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
        bg.inputs['Strength'].default_value = self.strength
        mapping.inputs['Rotation'].default_value[2] = self.rotation
        self.report({'INFO'}, "HDR ortam isigi olarak eklendi")
        return {'FINISHED'}


class PBRMASTER_OT_import_pbr_folder(ImportHelper, bpy.types.Operator):
    """Klasorden PBR texture setini YENI bir material olarak sahneye ekler (nesneye atamadan)"""
    bl_idname = "pbrmaster.import_pbr_folder"
    bl_label = "PBR Setini Material Olarak Iceri Aktar"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ""
    filter_glob: bpy.props.StringProperty(default="*", options={'HIDDEN'})
    directory: bpy.props.StringProperty(subtype='DIR_PATH')
    files: bpy.props.CollectionProperty(type=bpy.types.OperatorFileListElement)

    def execute(self, context):
        paths = [os.path.join(self.directory, f.name) for f in self.files]
        if not paths:
            for ext in ('*.png', '*.jpg', '*.jpeg'):
                paths.extend(glob.glob(os.path.join(self.directory, ext)))
        if not paths:
            self.report({'ERROR'}, "Texture bulunamadi!")
            return {'CANCELLED'}
        mat_name = os.path.basename(os.path.normpath(self.directory)) or "Imported_PBR"
        mat = bpy.data.materials.get(mat_name)
        if mat is None:
            mat = bpy.data.materials.new(mat_name)
        base_tex, ao_tex, count = build_pbr_material(mat, paths, use_ao=True)
        self.report({'INFO'}, "'%s' material olusturuldu (%d kanal)" % (mat_name, count))
        return {'FINISHED'}


# ------------------------------------------------------------------
# 7) Web'den PBR indirme ve nesneye ekleme
# ------------------------------------------------------------------

class PBRMASTER_OT_download_pbr(bpy.types.Operator):
    """Web'den (AmbientCG) PBR texture seti indirir ve secili nesneye atar"""
    bl_idname = "pbrmaster.download_pbr"
    bl_label = "Web'den PBR Indir ve Uygula"
    bl_options = {'REGISTER', 'UNDO'}

    search_term: bpy.props.StringProperty(name="Arama Terimi", default="wood")
    apply_to_object: bpy.props.BoolProperty(name="Nesneye Uygula", default=True)

    def execute(self, context):
        if not self.search_term:
            self.report({'ERROR'}, "Arama terimi girin!")
            return {'CANCELLED'}
        query = urllib.parse.quote(self.search_term)
        url = "https://ambientcg.com/api/v2/full_json?q=%s&type=Material&limit=5" % query
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Blender-PBRMaster/1.2'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode())
        except Exception as e:
            self.report({'ERROR'}, "API hatasi: %s" % e)
            return {'CANCELLED'}

        found = data.get('foundAssets', [])
        if not found:
            self.report({'WARNING'}, "Sonuc bulunamadi, tarayicida aciliyor...")
            webbrowser.open("https://ambientcg.com/search?q=%s" % query)
            return {'CANCELLED'}

        asset = found[0]
        download_url = None
        try:
            download_url = (asset.get('downloadFolders', {})
                            .get('default', {})
                            .get('downloadFiletypeCategories', {})
                            .get('zip', {})
                            .get('link'))
        except AttributeError:
            download_url = None
        if not download_url:
            asset_id = asset.get('assetId', '')
            download_url = "https://ambientcg.com/get?file=%s_2K-JPG.zip" % asset_id
        self.report({'INFO'}, "Indiriliyor: %s" % asset.get('assetId', asset.get('assetName', '?')))

        tmp_dir = tempfile.mkdtemp(prefix="pbrmaster_")
        zip_path = os.path.join(tmp_dir, "pbr.zip")
        try:
            req = urllib.request.Request(download_url, headers={'User-Agent': 'Blender-PBRMaster/1.2'})
            with urllib.request.urlopen(req, timeout=120) as resp, open(zip_path, 'wb') as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
            with zipfile.ZipFile(zip_path, 'r') as z:
                z.extractall(tmp_dir)
        except Exception as e:
            self.report({'ERROR'}, "Indirme hatasi: %s" % e)
            return {'CANCELLED'}

        tex_files = []
        for root, _, files in os.walk(tmp_dir):
            for fn in files:
                if fn.lower().endswith(('.png', '.jpg', '.jpeg')):
                    tex_files.append(os.path.join(root, fn))
        if not tex_files:
            self.report({'ERROR'}, "Indirilen arsivde texture bulunamadi!")
            return {'CANCELLED'}

        mat_name = asset.get('assetId', 'Downloaded_PBR')
        mat = bpy.data.materials.get(mat_name)
        if mat is None:
            mat = bpy.data.materials.new(mat_name)
        base_tex, ao_tex, count = build_pbr_material(mat, tex_files, use_ao=True)

        obj = context.active_object if self.apply_to_object else None
        if obj is not None and obj.type == 'MESH':
            obj.data.materials.clear()
            obj.data.materials.append(mat)

        self.report({'INFO'}, "'%s' indirildi ve %d kanal baglandi" % (mat_name, count))
        return {'FINISHED'}


class PBRMASTER_OT_open_web(bpy.types.Operator):
    """PBR kaynak sitelerini tarayicida acar"""
    bl_idname = "pbrmaster.open_web"
    bl_label = "PBR Kaynak Sitesini Ac"

    site: bpy.props.EnumProperty(
        name="Site",
        items=[('ambientcg', "AmbientCG", ""), ('polyhaven', "Poly Haven", ""),
               ('texturesone', "Textures One", "")],
        default='ambientcg')

    def execute(self, context):
        urls = {'ambientcg': 'https://ambientcg.com',
                'polyhaven': 'https://polyhaven.com/textures',
                'texturesone': 'https://www.textures.com'}
        webbrowser.open(urls[self.site])
        return {'FINISHED'}



# ------------------------------------------------------------------
# 8) Hazir malzeme presetleri
# ------------------------------------------------------------------

PRESETS = {
    'METAL':    dict(base=(0.6, 0.62, 0.65, 1.0), metallic=1.0, roughness=0.25),
    'PLASTIC':  dict(base=(0.8, 0.2, 0.15, 1.0), metallic=0.0, roughness=0.4),
    'GLASS':    dict(base=(0.95, 0.97, 1.0, 1.0), metallic=0.0, roughness=0.05,
                     transmission=1.0, ior=1.5),
    'WOOD':     dict(base=(0.45, 0.25, 0.1, 1.0), metallic=0.0, roughness=0.6),
    'LEATHER':  dict(base=(0.35, 0.2, 0.12, 1.0), metallic=0.0, roughness=0.55),
    'CERAMIC':  dict(base=(0.9, 0.9, 0.92, 1.0), metallic=0.0, roughness=0.15),
    'GROUND':   dict(base=(0.35, 0.28, 0.2, 1.0), metallic=0.0, roughness=0.9),
    'RUBBER':   dict(base=(0.05, 0.05, 0.05, 1.0), metallic=0.0, roughness=0.85),
    'EMISSIVE': dict(base=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.4,
                     emission_strength=5.0),
}

PRESET_NAMES = {
    'METAL': "Metal", 'PLASTIC': "Plastik", 'GLASS': "Cam",
    'WOOD': "Ahsap", 'LEATHER': "Deri", 'CERAMIC': "Seramik",
    'GROUND': "Toprak", 'RUBBER': "Kaucuk", 'EMISSIVE': "Isildayan",
}


class PBRMASTER_OT_apply_preset(bpy.types.Operator):
    """Tek tikla hazir PBR malzeme presetleri uygular (Extreme PBR tarzi)"""
    bl_idname = "pbrmaster.apply_preset"
    bl_label = "Preset Uygula"
    bl_options = {'REGISTER', 'UNDO'}

    preset: bpy.props.EnumProperty(
        name="Preset",
        items=[(k, PRESET_NAMES[k], "") for k in PRESETS.keys()],
        default='METAL')

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}
        mat = ensure_material(obj)
        bsdf = get_bsdf(mat)
        nt = mat.node_tree
        p = PRESETS[self.preset]

        def set_sock(names, value):
            sock = input_socket(bsdf, *names)
            if sock is None:
                return
            if any(l.to_socket == sock for l in nt.links):
                return  # bagli kanallara dokunma
            sock.default_value = value

        if 'base' in p:
            set_sock(('Base Color',), p['base'])
        set_sock(('Metallic',), p.get('metallic', 0.0))
        set_sock(('Roughness',), p.get('roughness', 0.5))
        set_sock(('IOR',), p.get('ior', 1.45))
        set_sock(('Transmission Weight', 'Transmission'), p.get('transmission', 0.0))
        set_sock(('Emission Strength',), p.get('emission_strength', 0.0))
        self.report({'INFO'}, "%s preseti uygulandi" % PRESET_NAMES[self.preset])
        return {'FINISHED'}


# ------------------------------------------------------------------
# 9) Toplu malzeme islemleri
# ------------------------------------------------------------------

class PBRMASTER_OT_copy_material_to_selected(bpy.types.Operator):
    """Aktif nesnenin malzemesini secili tum mesh nesnelerine kopyalar"""
    bl_idname = "pbrmaster.copy_material_to_selected"
    bl_label = "Malzemeyi Secililere Kopyala"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        src = get_active_object(context)
        if src is None or not src.data.materials or src.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        mats = [m for m in src.data.materials if m is not None]
        count = 0
        for o in context.selected_objects:
            if o == src or o.type != 'MESH':
                continue
            o.data.materials.clear()
            for m in mats:
                o.data.materials.append(m)
            count += 1
        self.report({'INFO'}, "%d nesneye malzeme kopyalandi" % count)
        return {'FINISHED'}


class PBRMASTER_OT_clear_materials(bpy.types.Operator):
    """Secili tum nesnelerin material slotlarini temizler"""
    bl_idname = "pbrmaster.clear_materials"
    bl_label = "Secililerin Malzemelerini Temizle"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        count = 0
        for o in context.selected_objects:
            if o.type == 'MESH' and len(o.data.materials) > 0:
                o.data.materials.clear()
                count += 1
        self.report({'INFO'}, "%d nesnenin malzemesi temizlendi" % count)
        return {'FINISHED'}


class PBRMASTER_OT_add_triplanar(bpy.types.Operator):
    """Aktif malzemedeki tum image texture'lara BOX (triplanar) mapping ekler.
    UV unwrap gerektirmeden calisir."""
    bl_idname = "pbrmaster.add_triplanar"
    bl_label = "Triplanar (Box) Mapping Ekle"
    bl_options = {'REGISTER', 'UNDO'}

    blend: bpy.props.FloatProperty(name="Karisma", default=0.2, min=0.0, max=1.0)

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None or not obj.data.materials or obj.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        mat = obj.data.materials[0]
        nt = mat.node_tree
        coord = None
        mapping = None
        for n in nt.nodes:
            if n.type == 'TEX_COORD':
                coord = n
            elif n.type == 'MAPPING':
                mapping = n
        if coord is None:
            coord = nt.nodes.new('ShaderNodeTexCoord')
            coord.location = (-900, 0)
        if mapping is None:
            mapping = nt.nodes.new('ShaderNodeMapping')
            mapping.location = (-700, 0)
            nt.links.new(coord.outputs['Generated'], mapping.inputs['Vector'])
        count = 0
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE' and 'Vector' in n.inputs:
                n.projection = 'BOX'
                n.projection_blend = self.blend
                if not n.inputs['Vector'].is_linked:
                    nt.links.new(mapping.outputs['Vector'], n.inputs['Vector'])
                count += 1
        self.report({'INFO'}, "%d texture'a triplanar uygulandi" % count)
        return {'FINISHED'}


class PBRMASTER_OT_add_color_variation(bpy.types.Operator):
    """Nesne bazli rastgele renk/parlaklik varyasyonu ekler (kopyalanan
    nesneler arasinda dogal farklilik yaratir)"""
    bl_idname = "pbrmaster.add_color_variation"
    bl_label = "Nesne Varyasyonu Ekle"
    bl_options = {'REGISTER', 'UNDO'}

    amount: bpy.props.FloatProperty(name="Miktar", default=0.15, min=0.0, max=0.5)

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None or not obj.data.materials or obj.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        mat = obj.data.materials[0]
        nt = mat.node_tree
        bsdf = get_bsdf(mat)
        sock = input_socket(bsdf, 'Base Color')
        if sock is None:
            self.report({'ERROR'}, "Base Color soketi bulunamadi!")
            return {'CANCELLED'}
        info = nt.nodes.new('ShaderNodeObjectInfo')
        info.location = (-900, -600)
        ramp = nt.nodes.new('ShaderNodeMapRange')
        ramp.location = (-700, -600)
        ramp.inputs['From Min'].default_value = 0.0
        ramp.inputs['From Max'].default_value = 1.0
        ramp.inputs['To Min'].default_value = 1.0 - self.amount
        ramp.inputs['To Max'].default_value = 1.0 + self.amount
        ramp.clamp = True
        hue = nt.nodes.new('ShaderNodeHueSaturation')
        hue.location = (-450, 300)
        nt.links.new(info.outputs['Random'], ramp.inputs['Value'])
        nt.links.new(ramp.outputs['Result'], hue.inputs['Value'])
        existing = [l for l in nt.links if l.to_socket == sock]
        if existing:
            l = existing[0]
            from_sock = l.from_socket
            nt.links.remove(l)
            nt.links.new(from_sock, hue.inputs['Color'])
        nt.links.new(hue.outputs['Color'], sock)
        self.report({'INFO'}, "Renk varyasyonu eklendi")
        return {'FINISHED'}


# ------------------------------------------------------------------
# 10) Gorunum kisayollari
# ------------------------------------------------------------------

class PBRMASTER_OT_set_shading(bpy.types.Operator):
    """3D gorunumu Solid / Material / Rendered arasinda degistirir"""
    bl_idname = "pbrmaster.set_shading"
    bl_label = "Gorunum Modu"
    bl_options = {'REGISTER'}

    shading: bpy.props.EnumProperty(
        name="Mod",
        items=[('SOLID', "Solid", ""), ('MATERIAL', "Material", ""),
               ('RENDERED', "Rendered", "")],
        default='MATERIAL')

    def execute(self, context):
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces.active.shading.type = self.shading
        return {'FINISHED'}


# ------------------------------------------------------------------
# 11) Gorsel yonetimi (pack / save / reload / eksik dosya)
# ------------------------------------------------------------------

class PBRMASTER_OT_pack_images(bpy.types.Operator):
    """Tum gorselleri .blend dosyasinin icine gomer (portable proje)"""
    bl_idname = "pbrmaster.pack_images"
    bl_label = "Tum Gorselleri Paketle"
    bl_options = {'REGISTER'}

    def execute(self, context):
        try:
            bpy.ops.file.pack_all()
        except RuntimeError as e:
            self.report({'ERROR'}, "Paketleme hatasi: %s" % e)
            return {'CANCELLED'}
        self.report({'INFO'}, "Tum gorseller paketlendi")
        return {'FINISHED'}


class PBRMASTER_OT_save_dirty_images(bpy.types.Operator):
    """Boyanmis/desenmis ama kaydedilmemis tum gorselleri kaydeder"""
    bl_idname = "pbrmaster.save_dirty_images"
    bl_label = "Degisen Gorselleri Kaydet"
    bl_options = {'REGISTER'}

    def execute(self, context):
        count = 0
        for img in bpy.data.images:
            if img.is_dirty and img.filepath:
                try:
                    img.save()
                    count += 1
                except RuntimeError:
                    pass
        self.report({'INFO'}, "%d gorsel kaydedildi" % count)
        return {'FINISHED'}


class PBRMASTER_OT_reload_images(bpy.types.Operator):
    """Disaridan duzenlenen texture dosyalarini yeniden yukler"""
    bl_idname = "pbrmaster.reload_images"
    bl_label = "Gorselleri Yeniden Yukle"
    bl_options = {'REGISTER'}

    def execute(self, context):
        try:
            bpy.ops.file.reload()
        except RuntimeError as e:
            self.report({'ERROR'}, "Yeniden yukleme hatasi: %s" % e)
            return {'CANCELLED'}
        self.report({'INFO'}, "Gorseller yeniden yuklendi")
        return {'FINISHED'}


class PBRMASTER_OT_report_missing(bpy.types.Operator):
    """Baglantisi kopuk (bulunamayan) texture dosyalarini raporlar"""
    bl_idname = "pbrmaster.report_missing"
    bl_label = "Eksik Dosyalari Raporla"

    def execute(self, context):
        missing = []
        for img in bpy.data.images:
            if img.source == 'FILE' and not img.packed_file:
                path = bpy.path.abspath(img.filepath)
                if not os.path.exists(path):
                    missing.append("%s -> %s" % (img.name, path))
        if missing:
            for m in missing:
                self.report({'WARNING'}, m)
            print("\n[PBR Master] Eksik dosyalar:")
            for m in missing:
                print("  " + m)
        else:
            self.report({'INFO'}, "Eksik dosya yok")
        return {'FINISHED'}


# ------------------------------------------------------------------
# 12) Malzeme gorsellerini disa aktarma
# ------------------------------------------------------------------

class PBRMASTER_OT_export_textures(bpy.types.Operator):
    """Aktif malzemedeki tum bagli gorselleri secilen klasore kaydeder/kopyalar.
    Boylece malzeme PBR seti olarak disa alinabilir (game engine aktarimi icin)."""
    bl_idname = "pbrmaster.export_textures"
    bl_label = "Malzeme Texture'larini Disa Aktar"
    bl_options = {'REGISTER'}

    directory: bpy.props.StringProperty(name="Hedef Klasor", subtype='DIR_PATH')

    def invoke(self, context, event):
        if not self.directory:
            self.directory = bpy.path.abspath("//")
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None or not obj.data.materials or obj.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        if not self.directory or not os.path.isdir(self.directory):
            self.report({'ERROR'}, "Gecerli bir klasor secin!")
            return {'CANCELLED'}
        mat = obj.data.materials[0]
        images = []
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None:
                if n.image not in images:
                    images.append(n.image)
        if not images:
            self.report({'WARNING'}, "Malzemede gorsel yok!")
            return {'CANCELLED'}
        count = 0
        for img in images:
            safe = "".join(c if c.isalnum() or c in ('_', '-', '.') else '_' for c in img.name)
            src = bpy.path.abspath(img.filepath) if img.filepath else ""
            if src and os.path.exists(src) and not img.is_dirty:
                dst = os.path.join(self.directory, os.path.basename(src))
                shutil.copy2(src, dst)
            else:
                dst = os.path.join(self.directory, safe + ".png")
                img.file_format = 'PNG'
                try:
                    img.save_render(dst, scene=context.scene)
                except RuntimeError as e:
                    self.report({'WARNING'}, "%s kaydedilemedi: %s" % (img.name, e))
                    continue
            count += 1
        self.report({'INFO'}, "%d gorsel '%s' klasorune aktarildi" % (count, self.directory))
        return {'FINISHED'}


# ------------------------------------------------------------------
# 13) Displacement kurulumu + tek tik PBR bake
# ------------------------------------------------------------------

class PBRMASTER_OT_setup_displacement(bpy.types.Operator):
    """Aktif malzemedeki displacement texture'i Cycles gercek displacement'a baglar"""
    bl_idname = "pbrmaster.setup_displacement"
    bl_label = "Cycles Displacement Kur"
    bl_options = {'REGISTER', 'UNDO'}

    subdivision: bpy.props.IntProperty(name="Subdivision Seviyesi", default=2, min=0, max=6)

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None or not obj.data.materials or obj.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        mat = obj.data.materials[0]
        nt = mat.node_tree
        disp_tex = None
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE' and n.label == 'Displacement':
                disp_tex = n
                break
        if disp_tex is None:
            for n in nt.nodes:
                if n.type == 'TEX_IMAGE' and not disp_tex:
                    disp_tex = n  # displacement yoksa ilk texture'i oner
        out = None
        for n in nt.nodes:
            if n.type == 'OUTPUT_MATERIAL':
                out = n
                break
        if out is None:
            self.report({'ERROR'}, "Material Output bulunamadi!")
            return {'CANCELLED'}
        if disp_tex is not None:
            link = nt.links.new(disp_tex.outputs['Color'], out.inputs['Displacement'])
            link.is_valid = True
        scene = context.scene
        try:
            scene.cycles.feature_set = 'EXPERIMENTAL'
        except (AttributeError, TypeError):
            pass
        if hasattr(obj.cycles, 'displacement_method'):
            obj.cycles.displacement_method = 'BOTH'
        if self.subdivision > 0:
            mod = None
            for m in obj.modifiers:
                if m.type == 'SUBSURF':
                    mod = m
                    break
            if mod is None:
                mod = obj.modifiers.new("PBR_Displace_Subdiv", 'SUBSURF')
            mod.subdivision_type = 'CATMULL_CLARK'
            mod.levels = self.subdivision
            mod.render_levels = self.subdivision
        self.report({'INFO'}, "Displacement kuruldu (Cycles: BOTH + %d seviye subdiv)" % self.subdivision)
        return {'FINISHED'}


class PBRMASTER_OT_bake_pbr(bpy.types.Operator):
    """Aktif nesnenin malzemesini Cycles ile PNG PBR setine bake eder
    (Base Color, Roughness, Metallic, Normal, Emission)"""
    bl_idname = "pbrmaster.bake_pbr"
    bl_label = "PBR Setini Bake Et (Cycles)"
    bl_options = {'REGISTER'}

    width: bpy.props.IntProperty(name="Genislik", default=1024, min=64, max=8192)
    height: bpy.props.IntProperty(name="Yukseklik", default=1024, min=64, max=8192)
    samples: bpy.props.IntProperty(name="Orneklem", default=32, min=1, max=4096)
    margin: bpy.props.IntProperty(name="Kenar Boslugu", default=16, min=0, max=64)
    use_base_color: bpy.props.BoolProperty(name="Base Color", default=True)
    use_roughness: bpy.props.BoolProperty(name="Roughness", default=True)
    use_metallic: bpy.props.BoolProperty(name="Metallic", default=True)
    use_normal: bpy.props.BoolProperty(name="Normal", default=True)
    use_emission: bpy.props.BoolProperty(name="Emission", default=False)
    directory: bpy.props.StringProperty(name="Hedef Klasor", subtype='DIR_PATH')

    def invoke(self, context, event):
        if not self.directory:
            self.directory = bpy.path.abspath("//")
        return context.window_manager.invoke_props_dialog(self, width=320)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "directory")
        row = layout.row(align=True)
        row.prop(self, "width")
        row.prop(self, "height")
        layout.prop(self, "samples")
        layout.prop(self, "margin")
        col = layout.column(align=True)
        col.prop(self, "use_base_color")
        col.prop(self, "use_roughness")
        col.prop(self, "use_metallic")
        col.prop(self, "use_normal")
        col.prop(self, "use_emission")

    def execute(self, context):
        obj = get_active_object(context)
        if obj is None:
            self.report({'ERROR'}, "Aktif mesh nesnesi yok!")
            return {'CANCELLED'}
        if not obj.data.materials or obj.data.materials[0] is None:
            self.report({'ERROR'}, "Aktif nesnede material yok!")
            return {'CANCELLED'}
        if not obj.data.uv_layers:
            self.report({'ERROR'}, "Once UV ekleyin (bake UV gerektirir)!")
            return {'CANCELLED'}
        if not self.directory or not os.path.isdir(self.directory):
            self.report({'ERROR'}, "Gecerli bir hedef klasor secin!")
            return {'CANCELLED'}

        jobs = []
        if self.use_base_color:
            jobs.append(('BaseColor', 'DIFFUSE', False))
        if self.use_roughness:
            jobs.append(('Roughness', 'ROUGHNESS', False))
        if self.use_metallic:
            jobs.append(('Metallic', 'EMIT', True))
        if self.use_normal:
            jobs.append(('Normal', 'NORMAL', False))
        if self.use_emission:
            jobs.append(('Emission', 'EMIT', False))
        if not jobs:
            self.report({'ERROR'}, "En az bir kanal secin!")
            return {'CANCELLED'}

        scene = context.scene
        mat = obj.data.materials[0]
        nt = mat.node_tree
        bsdf = get_bsdf(mat)
        old_engine = scene.render.engine
        old_samples = scene.cycles.samples if hasattr(scene, 'cycles') else 32
        try:
            scene.render.engine = 'CYCLES'
            scene.cycles.samples = self.samples
            scene.render.bake.margin = self.margin
        except (AttributeError, TypeError) as e:
            self.report({'ERROR'}, "Cycles ayarlanamadi: %s" % e)
            return {'CANCELLED'}

        set_mode('OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        context.view_layer.objects.active = obj

        em_col = input_socket(bsdf, 'Emission Color', 'Emission')
        em_str = input_socket(bsdf, 'Emission Strength')
        done = []
        try:
            for name, btype, metallic_trick in jobs:
                img = bpy.data.images.new(
                    "%s_%s" % (obj.name, name),
                    width=self.width, height=self.height,
                    alpha=False, is_data=(btype != 'DIFFUSE'))
                try:
                    img.colorspace_settings.name = 'sRGB' if btype == 'DIFFUSE' else 'Non-Color'
                except TypeError:
                    pass
                node = nt.nodes.new('ShaderNodeTexImage')
                node.image = img
                node.location = (800, -800)
                node.select = True
                nt.nodes.active = node

                saved_link = None
                saved_strength = None
                if metallic_trick and em_col is not None:
                    src = bsdf.inputs.get('Metallic')
                    existing = [l for l in nt.links if l.to_socket == em_col]
                    if existing:
                        saved_link = existing[0].from_socket
                        nt.links.remove(existing[0])
                    if src is not None:
                        nt.links.new(src, em_col)
                    if em_str is not None:
                        saved_strength = em_str.default_value
                        em_str.default_value = 1.0
                try:
                    if btype == 'DIFFUSE':
                        try:
                            scene.render.bake.pass_filter = {'COLOR'}
                        except (AttributeError, TypeError):
                            pass
                    bpy.ops.object.bake(type=btype)
                except RuntimeError as e:
                    self.report({'WARNING'}, "%s bake edilemedi: %s" % (name, e))
                    nt.nodes.remove(node)
                    bpy.data.images.remove(img)
                    continue
                finally:
                    if metallic_trick and em_col is not None:
                        for l in [l for l in nt.links if l.to_socket == em_col]:
                            nt.links.remove(l)
                        if saved_link is not None:
                            nt.links.new(saved_link, em_col)
                        if em_str is not None and saved_strength is not None:
                            em_str.default_value = saved_strength

                node.select = False
                path = os.path.join(self.directory, "%s_%s.png" % (obj.name, name))
                img.filepath_raw = path
                img.file_format = 'PNG'
                try:
                    img.save()
                    done.append(name)
                except RuntimeError as e:
                    self.report({'WARNING'}, "%s kaydedilemedi: %s" % (name, e))
        finally:
            scene.render.engine = old_engine
            try:
                scene.cycles.samples = old_samples
            except AttributeError:
                pass

        self.report({'INFO'}, "Bake tamamlandi: %s" % ", ".join(done))
        return {'FINISHED' if done else 'CANCELLED'}


# ------------------------------------------------------------------
# UI Panel
# ------------------------------------------------------------------

class PBRMASTER_PT_main_panel(bpy.types.Panel):
    bl_label = "PBR Master"
    bl_idname = "PBRMASTER_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'PBR Master'

    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        props = context.scene.pbrmaster_props

        # Gorunum kisayollari
        box = layout.box()
        box.label(text="Gorunum", icon='SHADING_RENDERED')
        row = box.row(align=True)
        row.operator("pbrmaster.set_shading", text="Solid").shading = 'SOLID'
        row.operator("pbrmaster.set_shading", text="Material").shading = 'MATERIAL'
        row.operator("pbrmaster.set_shading", text="Rendered").shading = 'RENDERED'

        box = layout.box()
        box.label(text="1. UV", icon='UV_DATA')
        col = box.column(align=True)
        col.operator("pbrmaster.add_uv", icon='MOD_UVPROJECT')
        col.operator("pbrmaster.add_simple_uv", icon='UV')

        box = layout.box()
        box.label(text="2. Texture Atama", icon='TEXTURE')
        col = box.column(align=True)
        op = col.operator("pbrmaster.assign_texture", icon='IMAGE_DATA')
        op.target = 'BASE_COLOR'
        col.operator("pbrmaster.assign_pbr_set", icon='FILE_IMAGE')

        box = layout.box()
        box.label(text="3. Texture Boyama", icon='BRUSHES_ALL')
        col = box.column(align=True)
        col.operator("pbrmaster.start_painting", icon='TPAINT_HLT')
        col.operator("pbrmaster.brush_settings", icon='BRUSH_DATA')

        box = layout.box()
        box.label(text="4. PBR Ayarlari", icon='MATERIAL')
        if obj and obj.data.materials and obj.data.materials[0] is not None:
            col = box.column(align=True)
            col.prop(props, "metallic")
            col.prop(props, "roughness")
            col.prop(props, "normal_strength")
            col.operator("pbrmaster.edit_pbr", icon='CHECKMARK')
        else:
            box.label(text="Once material atayin", icon='INFO')

        box = layout.box()
        box.label(text="5. Hazir Presetler", icon='PRESET')
        col = box.column(align=True)
        row = col.row(align=True)
        row.operator("pbrmaster.apply_preset", text="Metal").preset = 'METAL'
        row.operator("pbrmaster.apply_preset", text="Plastik").preset = 'PLASTIC'
        row.operator("pbrmaster.apply_preset", text="Cam").preset = 'GLASS'
        row = col.row(align=True)
        row.operator("pbrmaster.apply_preset", text="Ahsap").preset = 'WOOD'
        row.operator("pbrmaster.apply_preset", text="Deri").preset = 'LEATHER'
        row.operator("pbrmaster.apply_preset", text="Seramik").preset = 'CERAMIC'
        row = col.row(align=True)
        row.operator("pbrmaster.apply_preset", text="Toprak").preset = 'GROUND'
        row.operator("pbrmaster.apply_preset", text="Kaucuk").preset = 'RUBBER'
        row.operator("pbrmaster.apply_preset", text="Isildayan").preset = 'EMISSIVE'

        box = layout.box()
        box.label(text="6. Toplu Islemler", icon='GROUP')
        col = box.column(align=True)
        col.operator("pbrmaster.copy_material_to_selected", icon='DUPLICATE')
        col.operator("pbrmaster.clear_materials", icon='X')
        col.operator("pbrmaster.add_triplanar", icon='MOD_UVPROJECT')
        col.operator("pbrmaster.add_color_variation", icon='COLORSET_02_VEC')

        box = layout.box()
        box.label(text="7. HDR / PBR Import", icon='WORLD')
        col = box.column(align=True)
        col.operator("pbrmaster.import_hdr", icon='WORLD_DATA')
        col.operator("pbrmaster.import_pbr_folder", icon='FILE_FOLDER')

        box = layout.box()
        box.label(text="8. Web'den PBR Indir", icon='URL')
        col = box.column(align=True)
        col.prop(props, "search_term")
        col.operator("pbrmaster.download_pbr", icon='IMPORT')
        op = col.operator("pbrmaster.open_web", icon='URL')
        op.site = 'ambientcg'

        box = layout.box()
        box.label(text="9. Gorsel Yonetimi", icon='FILE_IMAGE')
        col = box.column(align=True)
        col.operator("pbrmaster.pack_images", icon='PACKAGE')
        col.operator("pbrmaster.save_dirty_images", icon='FILE_TICK')
        col.operator("pbrmaster.reload_images", icon='FILE_REFRESH')
        col.operator("pbrmaster.report_missing", icon='ERROR')
        col.operator("pbrmaster.export_textures", icon='EXPORT')

        box = layout.box()
        box.label(text="10. Bake / Displacement", icon='RENDER_STILL')
        col = box.column(align=True)
        col.operator("pbrmaster.bake_pbr", icon='RENDER_RESULT')
        col.operator("pbrmaster.setup_displacement", icon='MOD_DISPLACE')

class PBRMASTER_Props(bpy.types.PropertyGroup):
    metallic: bpy.props.FloatProperty(name="Metallic", default=0.0, min=0.0, max=1.0)
    roughness: bpy.props.FloatProperty(name="Roughness", default=0.5, min=0.0, max=1.0)
    normal_strength: bpy.props.FloatProperty(name="Normal Gucu", default=1.0, min=0.0, max=5.0)
    search_term: bpy.props.StringProperty(name="Arama", default="wood")


# ------------------------------------------------------------------
# Kayit / Kaldirma
# ------------------------------------------------------------------

classes = (
    PBRMASTER_Props,
    PBRMASTER_OT_add_uv,
    PBRMASTER_OT_add_simple_uv,
    PBRMASTER_OT_assign_texture,
    PBRMASTER_OT_assign_pbr_set,
    PBRMASTER_OT_start_painting,
    PBRMASTER_OT_brush_settings,
    PBRMASTER_OT_edit_pbr,
    PBRMASTER_OT_apply_preset,
    PBRMASTER_OT_copy_material_to_selected,
    PBRMASTER_OT_clear_materials,
    PBRMASTER_OT_add_triplanar,
    PBRMASTER_OT_add_color_variation,
    PBRMASTER_OT_set_shading,
    PBRMASTER_OT_pack_images,
    PBRMASTER_OT_save_dirty_images,
    PBRMASTER_OT_reload_images,
    PBRMASTER_OT_report_missing,
    PBRMASTER_OT_export_textures,
    PBRMASTER_OT_setup_displacement,
    PBRMASTER_OT_bake_pbr,
    PBRMASTER_OT_import_hdr,
    PBRMASTER_OT_import_pbr_folder,
    PBRMASTER_OT_download_pbr,
    PBRMASTER_OT_open_web,
    PBRMASTER_PT_main_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.pbrmaster_props = bpy.props.PointerProperty(type=PBRMASTER_Props)


def unregister():
    try:
        del bpy.types.Scene.pbrmaster_props
    except AttributeError:
        pass
    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass


if __name__ == "__main__":
    register()
