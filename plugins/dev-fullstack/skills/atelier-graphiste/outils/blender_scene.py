"""blender_scene.py -- skill atelier-graphiste, version 1.0 (02.12.2026). Construit et rend une scene avec bpy.

Lance par studio-blender.py rendre, avec le Python du venv bpy (3.13), sur un scene.json DEJA valide par
studio-blender.py (types, bornes, chemins, formats admis) : ce script ne revalide pas, il construit.
Ne pas le lancer a la main sur un scene.json brut.

Conventions : metres, z vers le haut ; soleil : elevation au-dessus de l'horizon, azimut compte depuis +y
vers +x ; une couleur hex est en sRGB (convertie en lineaire pour Blender) ; AgX transforme les couleurs :
un fond « #rrggbb » ne ressort pas a l'hex pres (pour un fond exact, rendre transparent et poser le fond en CSS).
Codes : 0 ; 1 erreur (trace Python) ; 3 look AgX inconnu (liste des looks admis affichee).
"""
import json, math, sys, time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

T0 = time.time()


def lineaire(hexa):
    def c(v):
        v = int(v, 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (c(hexa[1:3]), c(hexa[3:5]), c(hexa[5:7]), 1.0)


def noeuds(datablock):
    """Arbre de noeuds d'un materiau ou d'un monde (cree par defaut en 5.x ; use_nodes est deprecie)."""
    if datablock.node_tree is None:
        datablock.use_nodes = True
    return datablock.node_tree


def texture(nt, chemin, echelle, non_couleur):
    img = bpy.data.images.load(chemin, check_existing=True)
    if non_couleur:
        img.colorspace_settings.name = 'Non-Color'
    coord, mapping, tex = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping'), nt.nodes.new('ShaderNodeTexImage')
    mapping.inputs['Scale'].default_value = (1 / echelle,) * 3
    tex.image, tex.projection, tex.projection_blend = img, 'BOX', 0.2
    nt.links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
    return tex


def materiau(nom, m):
    mat = bpy.data.materials.new(nom)
    nt = noeuds(mat)
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = m['rugosite']
    tx = m.get('textures', {})
    base = None
    if 'couleur' in tx:
        base = texture(nt, tx['couleur'], tx['echelle_m'], False).outputs['Color']
        if m.get('couleur_hex'):  # teinte posee sur la texture
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1
            nt.links.new(base, mix.inputs[6]); mix.inputs[7].default_value = lineaire(m['couleur_hex'])
            base = mix.outputs[2]
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = lineaire(m.get('couleur_hex') or '#cccccc')
        base = rgb.outputs[0]
    if m['usure']['salissure'] > 0:
        # Salissure dans les creux : occlusion ambiante (multiplie le temps de rendu, essai du 02.12.2026).
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.3
        rampe = nt.nodes.new('ShaderNodeValToRGB')
        rampe.color_ramp.elements[0].position, rampe.color_ramp.elements[1].position = 0.35, 0.9
        sale = nt.nodes.new('ShaderNodeMix'); sale.data_type = 'RGBA'; sale.blend_type = 'MULTIPLY'
        nt.links.new(ao.outputs['AO'], rampe.inputs['Fac'])
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'MULTIPLY'; inv.inputs[1].default_value = m['usure']['salissure']
        un_moins = nt.nodes.new('ShaderNodeMath'); un_moins.operation = 'SUBTRACT'; un_moins.inputs[0].default_value = 1
        nt.links.new(rampe.outputs['Color'], un_moins.inputs[1]); nt.links.new(un_moins.outputs[0], inv.inputs[0])
        nt.links.new(inv.outputs[0], sale.inputs['Factor'])
        nt.links.new(base, sale.inputs[6]); sale.inputs[7].default_value = (0.35, 0.3, 0.27, 1)
        base = sale.outputs[2]
    nt.links.new(base, bsdf.inputs['Base Color'])
    if 'rugosite' in tx:
        nt.links.new(texture(nt, tx['rugosite'], tx['echelle_m'], True).outputs['Color'], bsdf.inputs['Roughness'])
    normale = None
    if 'normale' in tx:
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(texture(nt, tx['normale'], tx['echelle_m'], True).outputs['Color'], nm.inputs['Color'])
        normale = nm.outputs['Normal']
    if m['usure']['bosselage'] > 0:
        bruit = nt.nodes.new('ShaderNodeTexNoise'); bruit.inputs['Scale'].default_value = 40; bruit.inputs['Detail'].default_value = 8
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.3 * m['usure']['bosselage']
        nt.links.new(bruit.outputs['Fac'], bump.inputs['Height'])
        if normale:
            nt.links.new(normale, bump.inputs['Normal'])
        normale = bump.outputs['Normal']
    if normale:
        nt.links.new(normale, bsdf.inputs['Normal'])
    return mat


def prisme(nom, w, d, h):
    me = bpy.data.meshes.new(nom)
    v = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0), (0, -d / 2, h), (0, d / 2, h)]
    f = [(0, 3, 2, 1), (0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4)]
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new(nom, me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    return ob


def primitive(nom, p):
    bpy.ops.object.select_all(action='DESELECT')
    t, c = p['type'], p['cotes']
    if t == 'boite':
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.object; ob.scale = c
        bpy.ops.object.transform_apply(scale=True)
    elif t == 'cylindre':
        bpy.ops.mesh.primitive_cylinder_add(radius=c[0], depth=c[1], vertices=64)
    elif t == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=c[0], segments=64, ring_count=32)
    else:
        prisme(nom, *c)
    ob = bpy.context.object
    ob.name = nom
    if p['biseau_mm'] > 0:
        md = ob.modifiers.new('biseau', 'BEVEL')
        md.width, md.segments, md.limit_method = p['biseau_mm'] / 1000, 4, 'ANGLE'
    # Biseaux et surfaces courbes lisses, aretes vives a plus de 40 degres.
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return [ob]


def importer(nom, chemin):
    avant = set(bpy.data.objects)
    if chemin.lower().endswith('.obj'):
        bpy.ops.wm.obj_import(filepath=chemin)
    else:
        bpy.ops.import_scene.gltf(filepath=chemin)
    nouveaux = [o for o in bpy.data.objects if o not in avant]
    if not nouveaux:
        raise RuntimeError('%s : aucun objet importe' % chemin)
    racine = bpy.data.objects.new(nom, None)
    bpy.context.collection.objects.link(racine)
    for o in nouveaux:
        if o.parent is None:
            o.parent = racine
    return [racine] + nouveaux


def placer(ob, o):
    ob.location = o['position']
    ob.rotation_euler = [math.radians(a) for a in o['rotation']]
    ob.scale = [a * b for a, b in zip(ob.scale, o['echelle'])]


def bornes(obs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' for c in o.bound_box]
    return pts


def main():
    s = json.load(open(sys.argv[1], encoding='utf-8'))
    R = s['rendu']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    # Rendu : Cycles CPU, AgX.
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = R['echantillons']
    sc.cycles.use_denoising = R['debruitage']
    if R['debruitage']:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    if s.get('fils'):
        sc.render.threads_mode, sc.render.threads = 'FIXED', s['fils']
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = R['largeur'], R['hauteur'], 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.film_transparent = s['fond'] == 'transparent'
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = R['look']
    except TypeError as e:
        print('LOOK REFUSE : %s' % e, file=sys.stderr)
        sys.exit(3)
    sc.view_settings.exposure = R['exposition']

    # Monde : HDRI ou ciel physique, et fond vu par la camera.
    w = bpy.data.worlds.new('monde'); sc.world = w
    nt = noeuds(w)
    fond_noeud = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sortie_monde = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    L = s['lumiere']
    if 'hdri' in L:
        coord, mapping, env = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping'), nt.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(L['hdri'])
        mapping.inputs['Rotation'].default_value[2] = math.radians(L['rotation_deg'])
        nt.links.new(coord.outputs['Generated'], mapping.inputs['Vector'])
        nt.links.new(mapping.outputs['Vector'], env.inputs['Vector'])
        nt.links.new(env.outputs['Color'], fond_noeud.inputs['Color'])
        fond_noeud.inputs['Strength'].default_value = L['force']
    else:
        so = L['soleil']
        el, az = math.radians(so['elevation_deg']), math.radians(so['azimut_deg'])
        vers_soleil = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
        lum = bpy.data.lights.new('soleil', 'SUN')
        lum.energy, lum.angle = so['force'], math.radians(so['taille_deg'])
        lum.use_temperature, lum.temperature = True, so['temperature_k']
        ob = bpy.data.objects.new('soleil', lum); sc.collection.objects.link(ob)
        ob.rotation_euler = (-vers_soleil).to_track_quat('-Z', 'Y').to_euler()
        ciel = nt.nodes.new('ShaderNodeTexSky')
        ciel.sky_type = L['ciel']['type']
        # Le disque est porte par la lampe : le ciel ne donne que la lumiere diffuse.
        for attr, val in (('sun_disc', False), ('sun_elevation', el), ('sun_rotation', az),
                          ('sun_direction', vers_soleil)):
            if hasattr(ciel, attr):
                setattr(ciel, attr, val)
        nt.links.new(ciel.outputs['Color'], fond_noeud.inputs['Color'])
        fond_noeud.inputs['Strength'].default_value = L['ciel']['force']
    if s['fond'] not in ('transparent', 'hdri'):
        # La camera voit l'aplat ; l'eclairage reste celui du ciel ou de l'HDRI.
        aplat, chemin, mix = nt.nodes.new('ShaderNodeBackground'), nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMixShader')
        aplat.inputs['Color'].default_value = lineaire(s['fond'])
        nt.links.new(chemin.outputs['Is Camera Ray'], mix.inputs['Fac'])
        nt.links.new(fond_noeud.outputs['Background'], mix.inputs[1])
        nt.links.new(aplat.outputs['Background'], mix.inputs[2])
        nt.links.new(mix.outputs['Shader'], sortie_monde.inputs['Surface'])

    # Objets.
    poses = []
    for o in s['objets']:
        obs = importer(o['nom'], o['source']) if 'source' in o else primitive(o['nom'], o['primitive'])
        placer(obs[0], o)
        if 'materiau' in o:
            mat = materiau(o['nom'], o['materiau'])
            for x in obs:
                if x.type == 'MESH':
                    x.data.materials.clear(); x.data.materials.append(mat)
        poses.append((o['nom'], obs))

    # Sol : attrape-ombre (seule l'ombre reste, sur fond transparent) ou sol visible.
    bpy.ops.mesh.primitive_plane_add(size=400)
    sol = bpy.context.object; sol.name = 'sol'
    if s['sol']['attrape_ombre']:
        sol.is_shadow_catcher = True
    elif s['sol']['materiau']:
        sol.data.materials.append(materiau('sol', s['sol']['materiau']))

    # Camera.
    c = s['camera']
    cd = bpy.data.cameras.new('camera')
    cam = bpy.data.objects.new('camera', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = c['position']
    vise = Vector(c['cible']) - Vector(c['position'])
    cam.rotation_euler = vise.to_track_quat('-Z', 'Y').to_euler()
    cd.shift_x, cd.shift_y = c['decalage']
    cd.clip_end = 2000
    if c['type'] == 'orthographique':
        cd.type, cd.ortho_scale = 'ORTHO', c['largeur_vue_m']
    else:
        cd.lens = c['focale_mm']
    if 'profondeur_de_champ' in R:
        cd.dof.use_dof = True
        cd.dof.focus_distance = R['profondeur_de_champ']['distance']
        cd.dof.aperture_fstop = R['profondeur_de_champ']['ouverture']

    sc.render.filepath = s['sortie']
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    t2 = time.time()

    # Positions a l'ecran, en px de l'image (origine en haut a gauche) et en fractions.
    W, H = R['largeur'], R['hauteur']

    def ecran(p):
        v = world_to_camera_view(sc, cam, p)
        return {'x': round(v.x * W, 1), 'y': round((1 - v.y) * H, 1), 'fx': round(v.x, 4), 'fy': round(1 - v.y, 4), 'devant': v.z > 0}
    info = {'image': s['sortie'], 'largeur': W, 'hauteur': H, 'objets': {}, 'horizon': None,
            'temps_s': {'preparation': round(t1 - T0, 1), 'rendu': round(t2 - t1, 1)}, 'echantillons': R['echantillons'],
            'bpy': bpy.app.version_string}
    for nom, obs in poses:
        pts = bornes(obs)
        if not pts:
            continue
        mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
        centre = (mn + mx) / 2
        info['objets'][nom] = {'centre': ecran(centre), 'pied': ecran(Vector((centre.x, centre.y, mn.z))),
                               'haut': ecran(Vector((centre.x, centre.y, mx.z)))}
    avant = vise.copy(); avant.z = 0
    if avant.length > 1e-6:
        loin = Vector(c['position']) + avant.normalized() * 1e4
        info['horizon'] = ecran(loin)
    json.dump(info, open(s['sortie'] + '.info.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('MESURE echantillons=%d %dx%d preparation=%.1fs rendu=%.1fs' % (R['echantillons'], W, H, t1 - T0, t2 - t1))


if __name__ == '__main__':
    main()
