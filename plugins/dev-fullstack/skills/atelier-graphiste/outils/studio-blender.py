"""studio-blender.py -- skill atelier-graphiste, version 1.0 (02.12.2026). Rendu 3D par Blender (bpy), Cycles CPU.

Registre « profondeur et lumiere » : eclairage global, ombres douces, HDRI et matieres CC0, la ou three.js
(studio3d.html, desormais repli) n'a que des ombres de carte. Ce script ne construit aucune scene : il valide
un scene.json et le passe a blender_scene.py, lance avec le Python du venv ou bpy est installe. Aucune scene
d'essai n'y est devenue un prereglage.

Dependances : ce script, Python 3.9+ bibliotheque standard ; blender_scene.py, bpy 5.3.0 dans un venv
Python 3.13 isole (bpy n'a de roues que pour 3.13 exactement), hors de tout depot et hors de
paquets-python.json : son entree dans la liste est une decision du mainteneur (PROPOSITION-3.0 § 6.5, I13).

Usage :
  python3 studio-blender.py verifier  [--venv <dossier>]     Python 3.13 et bpy presents ; version ; code 2 sinon
  python3 studio-blender.py installer [--venv <dossier>]     une fois par machine, avant le premier rendu
  python3 studio-blender.py rendre <scene.json> --sortie <png> [--echantillons 64] [--largeur <px>] [--fils <n>]
                                   [--delai-max 1800] [--venv <dossier>]
Venv par defaut : ~/.cache/atelier-graphiste/venv-bpy (Linux, essaye le 02.12.2026) ;
%LOCALAPPDATA%\\atelier-graphiste\\venv-bpy (Windows, NON ESSAYE). installer : uv s'il est present
(uv venv -p 3.13, uv pip install --only-binary :all: bpy==5.3.0), sinon python3.13 -m venv et pip
--only-binary :all: ; ni l'un ni l'autre : refus, code 2. Environ 1 Go et 10 s en conteneur. Seul
installer appelle le reseau (PyPI).

Sorties de rendre : PNG RGBA ; <png>.info.json : positions a l'ecran (px de l'image, origine en haut a
gauche, et fractions) du centre et du pied de chaque objet et de l'horizon, pour poser le HTML par-dessus
comme avec studio3d.html. Codes : 0 ; 1 echec du rendu ; 2 bpy absent ou installation impossible ;
3 scene ou option refusee.

Moteur : Cycles sur processeur, debruitage OpenImageDenoise, transformation AgX. EEVEE n'est pas propose :
il echoue sans GPU dans le conteneur (essai du 02.12.2026 : Vulkan puis libEGL introuvables, code 134).
Temps mesures le 02.12.2026 (4 vCPU, 800 x 800) : 64 echantillons 26 s ; HDRI + occlusion (salissure) +
sous-surface 82 s. L'occlusion multiplie le temps : usure.salissure a 0 par defaut.

Securite : seuls des formats sans code entrent (.glb, .gltf, .obj, .hdr, .exr, .png, .jpg, .jpeg). Jamais
un .blend, qui peut porter des scripts. Les ressources CC0 (Poly Haven, ambientCG, Kenney) se telechargent
dans un dossier a elles et ne sont jamais executees.

Schema de scene.json (chemins relatifs au dossier du fichier ; [x, y, z] en metres, z vers le haut) :
{
  "camera": {"type": "perspective" | "orthographique", "focale_mm": 50, "largeur_vue_m": 9 (orthographique),
             "position": [x, y, z], "cible": [x, y, z], "decalage": [dx, dy]},
  "lumiere": {"hdri": "ciel.hdr", "rotation_deg": 0, "force": 1}
           | {"soleil": {"elevation_deg": 35, "azimut_deg": 210, "taille_deg": 8, "temperature_k": 5500, "force": 3},
              "ciel": {"type": "MULTIPLE_SCATTERING" | "SINGLE_SCATTERING" | "PREETHAM" | "HOSEK_WILKIE", "force": 0.3}},
  "objets": [{"source": "modele.glb" | null, "primitive": {"type": "boite" | "cylindre" | "sphere" | "prisme",
              "cotes": [...], "biseau_mm": 0},
              "position": [x, y, z], "rotation": [rx, ry, rz] (degres), "echelle": 1 | [sx, sy, sz],
              "materiau": {"couleur_hex": "#rrggbb", "rugosite": 0.6,
                           "textures": {"couleur": "c.jpg", "rugosite": "r.jpg", "normale": "n.png", "echelle_m": 1},
                           "usure": {"salissure": 0..1, "bosselage": 0..1}}}],
  "sol": {"attrape_ombre": true} | {"attrape_ombre": false, "materiau": {...}},
  "fond": "transparent" | "#rrggbb" | "hdri",
  "rendu": {"echantillons": 64, "debruitage": true, "look": "AgX - Medium High Contrast", "exposition": 0,
            "largeur": 1080, "hauteur": 1920, "profondeur_de_champ": {"distance": 12, "ouverture": 2.8}},
  "sortie": "heros.png" (facultatif ; --sortie le remplace)
}
Cotes des primitives : boite [x, y, z] ; cylindre [rayon, hauteur] ; sphere [rayon] ; prisme [largeur,
profondeur, hauteur] (toit a deux pans, faite selon y). Une primitive se pose par son centre (prisme : sa
base). Une texture de primitive se projette en boite, a l'echelle echelle_m.
Ajouts au schema de la specification (PROPOSITION-3.0 § 6.5), faute de quoi la scene ne se reglait pas :
largeur_vue_m (camera orthographique), soleil.force, ciel {type, force}, rendu.exposition,
textures.echelle_m, sol.materiau.
"""
import argparse, json, os, re, shutil, struct, subprocess, sys, tempfile

VERSION_BPY = '5.3.0'
ICI = os.path.dirname(os.path.abspath(__file__))
EXT_MODELES = ('.glb', '.gltf', '.obj')
EXT_HDRI = ('.hdr', '.exr')
EXT_TEXTURES = ('.png', '.jpg', '.jpeg', '.exr')
CIELS = ('SINGLE_SCATTERING', 'MULTIPLE_SCATTERING', 'PREETHAM', 'HOSEK_WILKIE')
PRIMITIVES = {'boite': 3, 'cylindre': 2, 'sphere': 1, 'prisme': 3}


class Sortie(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def venv_defaut():
    if os.name == 'nt':
        base = os.environ.get('LOCALAPPDATA')
        if not base:
            raise Sortie(2, 'LOCALAPPDATA absent : donner --venv')
        return os.path.join(base, 'atelier-graphiste', 'venv-bpy')
    return os.path.join(os.path.expanduser('~'), '.cache', 'atelier-graphiste', 'venv-bpy')


def python_du_venv(venv):
    return os.path.join(venv, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(venv, 'bin', 'python')


def dans_un_depot(chemin):
    """Premier dossier parent qui porte un .git, ou None : le venv (1 Go) n'entre jamais dans un depot."""
    p = os.path.abspath(chemin)
    while True:
        if os.path.exists(os.path.join(p, '.git')):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            return None
        p = parent


def sonder(venv):
    py = python_du_venv(venv)
    if not os.path.isfile(py):
        raise Sortie(2, 'pas de venv bpy dans %s ; lancer : python3 studio-blender.py installer' % venv)
    try:
        r = subprocess.run([py, '-I', '-c', 'import sys, bpy; print(bpy.app.version_string, "%d.%d.%d" % sys.version_info[:3])'],
                           capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise Sortie(2, 'import bpy depasse 120 s dans %s' % venv)
    if r.returncode != 0:
        raise Sortie(2, 'import bpy echoue dans %s : %s' % (venv, (r.stderr.strip().splitlines() or ['?'])[-1]))
    bpy_v, py_v = r.stdout.split()[-2:]
    return py, bpy_v, py_v


def cmd_verifier(a):
    py, bpy_v, py_v = sonder(a.venv)
    print('bpy %s sous Python %s : %s' % (bpy_v, py_v, py))
    if bpy_v != VERSION_BPY:
        print('NOTE : version %s, %s attendue' % (bpy_v, VERSION_BPY), file=sys.stderr)
    return 0


def lancer(cmd, delai):
    print('$ ' + ' '.join(cmd))
    try:
        r = subprocess.run(cmd, timeout=delai)
    except subprocess.TimeoutExpired:
        raise Sortie(2, 'delai de %d s depasse : %s' % (delai, cmd[0]))
    if r.returncode != 0:
        raise Sortie(2, 'echec (code %d) : %s' % (r.returncode, ' '.join(cmd)))


def cmd_installer(a):
    depot = dans_un_depot(a.venv)
    if depot:
        raise Sortie(3, '%s est dans le depot %s : le venv bpy (1 Go) se pose hors de tout depot' % (a.venv, depot))
    try:
        py, bpy_v, py_v = sonder(a.venv)
        if bpy_v == VERSION_BPY:
            print('deja installe : bpy %s sous Python %s (%s)' % (bpy_v, py_v, a.venv))
            return 0
    except Sortie:
        pass
    uv = shutil.which('uv')
    # Sans uv : python3.13, ou sous Windows le lanceur py -3.13.
    py313 = [shutil.which('python3.13')] if shutil.which('python3.13') else \
        ([shutil.which('py'), '-3.13'] if os.name == 'nt' and shutil.which('py') else None)
    if not uv and not py313:
        raise Sortie(2, 'ni uv ni python3.13 sur cette machine : bpy %s exige Python 3.13 exactement' % VERSION_BPY)
    print('installation de bpy==%s dans %s (environ 1 Go, depuis PyPI)' % (VERSION_BPY, a.venv))
    if uv:
        lancer([uv, 'venv', '-p', '3.13', a.venv], 600)
        lancer([uv, 'pip', 'install', '-p', python_du_venv(a.venv), '--only-binary', ':all:', 'bpy==' + VERSION_BPY], 1800)
    elif py313:
        lancer(py313 + ['-m', 'venv', a.venv], 600)
        lancer([python_du_venv(a.venv), '-m', 'pip', 'install', '--only-binary', ':all:', 'bpy==' + VERSION_BPY], 1800)
    py, bpy_v, py_v = sonder(a.venv)
    print('installe : bpy %s sous Python %s (%s)' % (bpy_v, py_v, py))
    return 0


# ---------- validation de scene.json ----------

def nombre(v, ou, mini=None, maxi=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise Sortie(3, '%s : nombre attendu, %r recu' % (ou, v))
    if (mini is not None and v < mini) or (maxi is not None and v > maxi):
        raise Sortie(3, '%s : %r hors de [%s, %s]' % (ou, v, mini, maxi))
    return float(v)


def vecteur(v, n, ou):
    if not isinstance(v, list) or len(v) != n:
        raise Sortie(3, '%s : liste de %d nombres attendue, %r recu' % (ou, n, v))
    return [nombre(x, ou) for x in v]


def couleur(v, ou):
    if not isinstance(v, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', v):
        raise Sortie(3, '%s : #rrggbb attendu, %r recu' % (ou, v))
    return v


def fichier(v, base, exts, ou):
    if not isinstance(v, str) or not v:
        raise Sortie(3, '%s : chemin attendu' % ou)
    ext = os.path.splitext(v)[1].lower()
    if ext == '.blend':
        raise Sortie(3, '%s : .blend refuse (peut porter des scripts) ; exporter en glTF' % ou)
    if ext not in exts:
        raise Sortie(3, '%s : %s refuse ; formats admis : %s' % (ou, ext or 'sans extension', ', '.join(exts)))
    p = os.path.realpath(os.path.join(base, v))
    if not os.path.isfile(p):
        raise Sortie(3, '%s : fichier absent : %s' % (ou, p))
    return p


def cles(d, admises, ou):
    if not isinstance(d, dict):
        raise Sortie(3, '%s : objet attendu' % ou)
    inconnues = set(d) - set(admises)
    if inconnues:
        raise Sortie(3, '%s : cle(s) inconnue(s) %s ; admises : %s' % (ou, ', '.join(sorted(inconnues)), ', '.join(admises)))


def materiau(m, base, ou):
    cles(m, ('couleur_hex', 'rugosite', 'textures', 'usure'), ou)
    # Sans couleur_hex : gris neutre, ou la texture de couleur telle quelle (blender_scene.py).
    out = {'couleur_hex': couleur(m['couleur_hex'], ou + '.couleur_hex') if 'couleur_hex' in m else None,
           'rugosite': nombre(m.get('rugosite', 0.6), ou + '.rugosite', 0, 1)}
    if 'textures' in m:
        t = m['textures']
        cles(t, ('couleur', 'rugosite', 'normale', 'echelle_m'), ou + '.textures')
        out['textures'] = {k: fichier(t[k], base, EXT_TEXTURES, '%s.textures.%s' % (ou, k)) for k in ('couleur', 'rugosite', 'normale') if k in t}
        out['textures']['echelle_m'] = nombre(t.get('echelle_m', 1), ou + '.textures.echelle_m', 0.001)
    u = m.get('usure', {})
    cles(u, ('salissure', 'bosselage'), ou + '.usure')
    out['usure'] = {k: nombre(u.get(k, 0), '%s.usure.%s' % (ou, k), 0, 1) for k in ('salissure', 'bosselage')}
    return out


def valider(chemin, a):
    try:
        s = json.load(open(chemin, encoding='utf-8'))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise Sortie(3, 'scene illisible : %s' % e)
    base = os.path.dirname(os.path.abspath(chemin))
    cles(s, ('camera', 'lumiere', 'objets', 'sol', 'fond', 'rendu', 'sortie'), 'scene')
    for k in ('camera', 'lumiere', 'objets', 'rendu'):
        if k not in s:
            raise Sortie(3, 'scene : cle %s obligatoire' % k)
    c = s['camera']
    cles(c, ('type', 'focale_mm', 'largeur_vue_m', 'position', 'cible', 'decalage'), 'camera')
    cam = {'type': c.get('type', 'perspective'), 'position': vecteur(c.get('position'), 3, 'camera.position'),
           'cible': vecteur(c.get('cible'), 3, 'camera.cible'), 'decalage': vecteur(c.get('decalage', [0, 0]), 2, 'camera.decalage')}
    if cam['type'] == 'perspective':
        cam['focale_mm'] = nombre(c.get('focale_mm', 50), 'camera.focale_mm', 8, 600)
    elif cam['type'] == 'orthographique':
        if 'largeur_vue_m' not in c:
            raise Sortie(3, 'camera orthographique : largeur_vue_m obligatoire')
        cam['largeur_vue_m'] = nombre(c['largeur_vue_m'], 'camera.largeur_vue_m', 0.01)
    else:
        raise Sortie(3, 'camera.type : perspective ou orthographique, %r recu' % cam['type'])
    if cam['position'] == cam['cible']:
        raise Sortie(3, 'camera : position et cible confondues')
    L = s['lumiere']
    cles(L, ('hdri', 'rotation_deg', 'force', 'soleil', 'ciel'), 'lumiere')
    if ('hdri' in L) == ('soleil' in L):
        raise Sortie(3, 'lumiere : hdri OU soleil, un et un seul')
    if 'hdri' in L:
        lum = {'hdri': fichier(L['hdri'], base, EXT_HDRI, 'lumiere.hdri'), 'rotation_deg': nombre(L.get('rotation_deg', 0), 'lumiere.rotation_deg'),
               'force': nombre(L.get('force', 1), 'lumiere.force', 0)}
    else:
        so = L['soleil']
        cles(so, ('elevation_deg', 'azimut_deg', 'taille_deg', 'temperature_k', 'force'), 'lumiere.soleil')
        lum = {'soleil': {'elevation_deg': nombre(so.get('elevation_deg', 35), 'soleil.elevation_deg', -10, 90),
                          'azimut_deg': nombre(so.get('azimut_deg', 210), 'soleil.azimut_deg'),
                          'taille_deg': nombre(so.get('taille_deg', 8), 'soleil.taille_deg', 0, 90),
                          'temperature_k': nombre(so.get('temperature_k', 5500), 'soleil.temperature_k', 1000, 20000),
                          'force': nombre(so.get('force', 3), 'soleil.force', 0)}}
        ci = L.get('ciel', {'type': 'MULTIPLE_SCATTERING', 'force': 0.3})
        cles(ci, ('type', 'force'), 'lumiere.ciel')
        t = ci.get('type', 'MULTIPLE_SCATTERING')
        if t == 'NISHITA':
            raise Sortie(3, 'lumiere.ciel.type NISHITA refuse par bpy 5.3 ; admis : %s' % ', '.join(CIELS))
        if t not in CIELS:
            raise Sortie(3, 'lumiere.ciel.type %r ; admis : %s' % (t, ', '.join(CIELS)))
        lum['ciel'] = {'type': t, 'force': nombre(ci.get('force', 0.3), 'lumiere.ciel.force', 0)}
    if not isinstance(s['objets'], list) or not s['objets']:
        raise Sortie(3, 'objets : liste non vide attendue')
    objets = []
    for i, o in enumerate(s['objets']):
        ou = 'objets[%d]' % i
        cles(o, ('source', 'primitive', 'position', 'rotation', 'echelle', 'materiau', 'nom'), ou)
        if bool(o.get('source')) == bool(o.get('primitive')):
            raise Sortie(3, '%s : source OU primitive, un et un seul' % ou)
        e = o.get('echelle', 1)
        ob = {'nom': str(o.get('nom', 'objet-%d' % i)), 'position': vecteur(o.get('position', [0, 0, 0]), 3, ou + '.position'),
              'rotation': vecteur(o.get('rotation', [0, 0, 0]), 3, ou + '.rotation'),
              'echelle': [nombre(e, ou + '.echelle', 0.0001)] * 3 if not isinstance(e, list) else vecteur(e, 3, ou + '.echelle')}
        if o.get('source'):
            ob['source'] = fichier(o['source'], base, EXT_MODELES, ou + '.source')
        else:
            p = o['primitive']
            cles(p, ('type', 'cotes', 'biseau_mm'), ou + '.primitive')
            if p.get('type') not in PRIMITIVES:
                raise Sortie(3, '%s.primitive.type %r ; admis : %s' % (ou, p.get('type'), ', '.join(PRIMITIVES)))
            ob['primitive'] = {'type': p['type'], 'cotes': [nombre(x, ou + '.cotes', 0.0001) for x in vecteur(p.get('cotes'), PRIMITIVES[p['type']], ou + '.primitive.cotes')],
                               'biseau_mm': nombre(p.get('biseau_mm', 0), ou + '.primitive.biseau_mm', 0)}
        if 'materiau' in o:
            ob['materiau'] = materiau(o['materiau'], base, ou + '.materiau')
        objets.append(ob)
    sol = s.get('sol', {'attrape_ombre': True})
    cles(sol, ('attrape_ombre', 'materiau'), 'sol')
    if not isinstance(sol.get('attrape_ombre', True), bool):
        raise Sortie(3, 'sol.attrape_ombre : true ou false')
    sol = {'attrape_ombre': sol.get('attrape_ombre', True), 'materiau': materiau(sol['materiau'], base, 'sol.materiau') if 'materiau' in sol else None}
    fond = s.get('fond', 'transparent')
    if fond not in ('transparent', 'hdri'):
        couleur(fond, 'fond')
    if fond == 'hdri' and 'hdri' not in lum:
        raise Sortie(3, 'fond hdri sans lumiere.hdri')
    R = s['rendu']
    cles(R, ('echantillons', 'debruitage', 'look', 'exposition', 'largeur', 'hauteur', 'profondeur_de_champ'), 'rendu')
    rendu = {'echantillons': int(nombre(a.echantillons if a.echantillons is not None else R.get('echantillons', 64), 'echantillons', 1, 4096)),
             'debruitage': R.get('debruitage', True), 'look': str(R.get('look', 'AgX - Medium High Contrast')),
             'exposition': nombre(R.get('exposition', 0), 'rendu.exposition', -10, 10),
             'largeur': int(nombre(R.get('largeur', 1080), 'rendu.largeur', 16, 8192)),
             'hauteur': int(nombre(R.get('hauteur', 1920), 'rendu.hauteur', 16, 8192))}
    if not isinstance(rendu['debruitage'], bool):
        raise Sortie(3, 'rendu.debruitage : true ou false')
    if 'sortie' in s:
        print('NOTE : scene.sortie (%s) ignoree, --sortie la remplace' % s['sortie'], file=sys.stderr)
    if a.largeur:
        rendu['hauteur'] = max(16, round(rendu['hauteur'] * a.largeur / rendu['largeur']))
        rendu['largeur'] = a.largeur
    if 'profondeur_de_champ' in R:
        d = R['profondeur_de_champ']
        cles(d, ('distance', 'ouverture'), 'rendu.profondeur_de_champ')
        rendu['profondeur_de_champ'] = {'distance': nombre(d.get('distance'), 'profondeur_de_champ.distance', 0.01),
                                        'ouverture': nombre(d.get('ouverture'), 'profondeur_de_champ.ouverture', 0.5, 128)}
    return {'camera': cam, 'lumiere': lum, 'objets': objets, 'sol': sol, 'fond': fond, 'rendu': rendu,
            'fils': a.fils, 'sortie': os.path.abspath(a.sortie)}


def taille_png(chemin):
    with open(chemin, 'rb') as f:
        t = f.read(26)
    if t[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    w, h = struct.unpack('>II', t[16:24])
    return w, h, t[25]


def cmd_rendre(a):
    if a.fils is not None and a.fils < 1:
        raise Sortie(3, '--fils %d : 1 au moins' % a.fils)
    if a.largeur is not None and not 16 <= a.largeur <= 8192:
        raise Sortie(3, '--largeur %d hors de [16, 8192]' % a.largeur)
    if not a.sortie.lower().endswith('.png'):
        raise Sortie(3, '--sortie doit finir par .png')
    scene = valider(a.scene, a)
    py, bpy_v, _ = sonder(a.venv)
    os.makedirs(os.path.dirname(scene['sortie']) or '.', exist_ok=True)
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(scene, f)
        valide = f.name
    try:
        cmd = [py, '-I', os.path.join(ICI, 'blender_scene.py'), valide]
        print('$ ' + ' '.join(cmd) + '   (bpy %s, %d echantillons, %d x %d, fils %s)'
              % (bpy_v, scene['rendu']['echantillons'], scene['rendu']['largeur'], scene['rendu']['hauteur'], a.fils or 'tous'))
        try:
            r = subprocess.run(cmd, timeout=a.delai_max)
        except subprocess.TimeoutExpired:
            raise Sortie(1, 'rendu au-dela de %d s' % a.delai_max)
    finally:
        os.unlink(valide)
    if r.returncode == 3:
        raise Sortie(3, 'scene refusee par blender_scene.py (message ci-dessus)')
    if r.returncode != 0:
        raise Sortie(1, 'blender_scene.py a echoue (code %d)' % r.returncode)
    t = taille_png(scene['sortie']) if os.path.isfile(scene['sortie']) else None
    if not t:
        raise Sortie(1, 'aucun PNG valide ecrit en %s' % scene['sortie'])
    if (t[0], t[1]) != (scene['rendu']['largeur'], scene['rendu']['hauteur']) or t[2] != 6:
        raise Sortie(1, 'PNG %dx%d type %d, attendu %dx%d RGBA' % (t[0], t[1], t[2], scene['rendu']['largeur'], scene['rendu']['hauteur']))
    if not os.path.isfile(scene['sortie'] + '.info.json'):
        raise Sortie(1, 'positions a l ecran non ecrites (%s.info.json)' % scene['sortie'])
    print('%s : %dx%d RGBA ; positions : %s.info.json' % (scene['sortie'], t[0], t[1], scene['sortie']))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    s = p.add_subparsers(dest='cmd', required=True)
    v = s.add_parser('verifier'); i = s.add_parser('installer')
    r = s.add_parser('rendre'); r.add_argument('scene'); r.add_argument('--sortie', required=True)
    r.add_argument('--echantillons', type=int); r.add_argument('--largeur', type=int)
    r.add_argument('--fils', type=int, help='processeurs pour ce rendu (plusieurs rendus en parallele se les partagent)')
    r.add_argument('--delai-max', type=int, default=1800)
    for x in (v, i, r):
        x.add_argument('--venv', help='dossier du venv bpy (defaut : ~/.cache/atelier-graphiste/venv-bpy)')
    a = p.parse_args()
    try:
        a.venv = os.path.abspath(a.venv) if a.venv else venv_defaut()
        code = {'verifier': cmd_verifier, 'installer': cmd_installer, 'rendre': cmd_rendre}[a.cmd](a)
    except Sortie as e:
        print('%s : %s' % ({1: 'ECHEC', 2: 'BPY ABSENT', 3: 'REFUSE'}.get(e.code, 'ERREUR'), e), file=sys.stderr)
        code = e.code
    sys.exit(code)


if __name__ == '__main__':
    main()
