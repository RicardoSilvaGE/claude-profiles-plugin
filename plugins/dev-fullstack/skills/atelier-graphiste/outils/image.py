"""image.py -- skill atelier-graphiste, version 1.0 (02.12.2026). Modele d'image Gemini (« Nano Banana »).

Sert au heros, a l'illustration et a la matiere d'une variante ; jamais au texte ni aux controles, qui
restent en HTML (decision du proprietaire du profil, 02.12.2026).

Forme de l'API relue sur la documentation officielle le 02.12.2026 (rien ici n'est pris d'ailleurs) :
  https://ai.google.dev/gemini-api/docs/image-generation (redirige vers
      https://aistudio.google.com/docs/image-generation) : modeles, requete REST, images de reference,
      response_format {type: image, aspect_ratio, image_size}, rapports et tailles par modele ;
  https://aistudio.google.com/api-reference/interactions-api : POST /v1beta/interactions, champs input,
      response_format, store, status, steps[].content[] (ImageContent : type, data, mime_type), errors ;
  https://aistudio.google.com/docs/interactions-breaking-changes-may-2026 : en-tete Api-Revision 2026-05-20,
      reponse en steps (model_output) a la place de outputs ;
  https://aistudio.google.com/docs/interactions-overview : store=false (sinon conserve 55 jours, tier payant) ;
  https://aistudio.google.com/docs/api-errors : codes HTTP, codes de refus (image_safety, ...), {error: {code, message}} ;
  https://aistudio.google.com/api-reference/models : GET /v1beta/models/{model}, pour verifier sans generer ;
  https://aistudio.google.com/docs/pricing : prix par image de sortie (table PRIX ci-dessous).
Non documente, donc non expose : la transparence (detourer la fait localement) ; un champ qui donne un role
a une image de reference (le role passe par une ligne de texte avant l'image, en clair dans le journal) ;
le nombre de references d'objet ou de style pour gemini-3.1-flash-lite-image (« not optimized for multiple
reference inputs ») ; les tailles et rapports de ce modele, hors 1K.
gemini-2.5-flash-image n'est pas propose : la page des prix le dit deprecie, a remplacer.

Usage :
  python3 -I image.py verifier [--modele <id>] [--cle-env <NOM>] [--delai-max 30]
  python3 -I image.py generer --modele <id> --prompt <fichier.txt> --tirages <n> --taille <1K|2K>
                              --donnees <fichier de donnees> [--autoriser <mot>]... [--ref <role>:<png>]... --sortie <dossier>
                              [--format <rapport>] [--journal <fichier>] [--delai-max 120] [--cle-env <NOM>]
  python3 -I image.py tirages <dossier> [--zone fx,fy,fl,fh]      planche contact + decoupes agrandies (Pillow)
  python3 -I image.py detourer <png> --fond <hex> [--tolerance 12] [--sortie <png>]   PNG avec alpha (numpy, Pillow)

Acces : AUCUNE cle dans ce script, dans une commande ni dans un fichier. Sans --cle-env, la requete part
sans en-tete d'authentification : en session cloud, le proxy de l'environnement ajoute x-goog-api-key pour
generativelanguage.googleapis.com. --cle-env <NOM> lit la cle dans la variable d'environnement NOM (poste
Windows) ; elle n'est jamais ecrite, journalisee ni affichee. Proxy et certificats : ceux de l'environnement
(HTTPS_PROXY, SSL_CERT_FILE), lus par urllib.

Garde de sortie : --donnees est obligatoire. Les valeurs textuelles de quatre caracteres et plus du fichier
(JSON : valeurs, pas les cles ; CSV : cellules hors ligne d'en-tete ; texte : chaque ligne non vide) ne
doivent pas figurer dans le prompt comme mot entier (casse et espaces ignores) : sinon code 3, la valeur
nommee. Vocabulaire non bloque, toujours un mot seul ecrit en minuscules : celui qui revient au moins deux fois
dans les donnees (« casier »), celui d'un champ JSON a modalites (trois occurrences au moins, deux tiers de
valeurs distinctes au plus : une couleur, un statut), et chaque --autoriser <mot>, ecrit au journal. Un nom, un lieu, un
montant restent bloques. Une paraphrase passe : la regle de la fiche reste. --ref n'accepte qu'un fichier sous <parent de --sortie>/refs/
(dossier de la variante : img/ et refs/ y sont freres).

Sorties : <sortie>/<id>-t<k>.<png|jpg|webp> (id = nom du fichier de prompt ; l'extension suit l'image recue,
l'API pouvant rendre du JPEG) ; une ligne par appel dans le journal (par defaut <parent de --sortie>/
journal-images.jsonl) : date, modele, prompt integral, references et leur SHA-256, tirage, code HTTP,
statut, fichier, duree, cout estime (sortie seule ; reflexion et entree non chiffrees).
Codes : 0 ; 1 erreur de l'API (refus pour securite, reponse sans image, 4xx, 5xx apres trois reprises,
delai depasse) ; 2 pas d'acces (401, 402, 403, refus du proxy, cle absente : le registre prend son outil en code) ;
3 entree refusee.
Reprises : trois, attente croissante (2, 4, 8 s, ou Retry-After si plus long, 60 s au plus), sur 429 et 5xx.
--point-acces : pour le banc seulement, un faux serveur en http://127.0.0.1 ou http://localhost ; tout autre
hote que generativelanguage.googleapis.com est refuse.
"""
import argparse, base64, binascii, csv, datetime, hashlib, http.client, json, os, re, socket, struct, sys, time
import urllib.error, urllib.parse, urllib.request

HOTE = 'https://generativelanguage.googleapis.com'
REVISION = '2026-05-20'
RATIOS_14 = ['1:1', '1:4', '1:8', '2:3', '3:2', '3:4', '4:1', '4:3', '4:5', '5:4', '8:1', '9:16', '16:9', '21:9']
RATIOS_10 = ['1:1', '2:3', '3:2', '3:4', '4:3', '4:5', '5:4', '9:16', '16:9', '21:9']
# Prix d'une image de sortie en USD, niveau standard (pricing, lu le 02.12.2026). refs : (total, par role)
# d'apres « Use up to 14 reference images » ; None = non documente.
MODELES = {
    'gemini-nano-banana-2.1': {'prix': {'1K': 0.0336, '2K': 0.0504}, 'ratios': RATIOS_14,
                               'refs': (14, {'objet': 10, 'style': None, 'composition': None})},
    'gemini-3.1-flash-image': {'prix': {'1K': 0.067, '2K': 0.101}, 'ratios': RATIOS_14,
                               'refs': (14, {'objet': 10, 'style': None, 'composition': None})},
    'gemini-3.1-flash-lite-image': {'prix': {'1K': 0.0336}, 'ratios': None, 'refs': (None, {})},
    'gemini-3-pro-image': {'prix': {'1K': 0.134, '2K': 0.134}, 'ratios': RATIOS_10,
                           'refs': (14, {'objet': 6, 'style': 3, 'composition': None})},
}
# Consigne posee avant chaque image de reference : l'API n'a pas de champ de role.
ROLES = {
    'style': 'Reference image %d - role: style. Use only its technique, palette and light; do not copy its subject or layout.',
    'objet': 'Reference image %d - role: object. Keep the shape of this object faithfully.',
    'composition': 'Reference image %d - role: composition. Follow only its framing and layout.',
}
BLOQUE = {'safety', 'recitation', 'language', 'prohibited_content', 'spii', 'blocklist', 'image_safety',
          'image_prohibited_content', 'image_recitation', 'image_other', 'content_blocked', 'no_image'}


class Sortie(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def dire(msg):
    print(msg, file=sys.stderr)


# ---------- entrees ----------

def valeurs_donnees(chemin, autorises=()):
    """Valeurs textuelles de quatre caracteres et plus : ce qui ne doit pas sortir vers Google.

    Le vocabulaire en est retire : un mot seul repete dans les donnees est une categorie (couleur, statut),
    pas une donnee propre ; bloquer « blanc » refusait tout prompt qui decrit un papier (essai du 02.12.2026).
    """
    try:
        brut = open(chemin, encoding='utf-8').read()
    except (OSError, UnicodeDecodeError) as e:
        raise Sortie(3, '--donnees illisible : %s' % e)
    ext = os.path.splitext(chemin)[1].lower()
    vals, categories = [], set()
    if ext == '.json':
        try:
            data = json.loads(brut)
        except json.JSONDecodeError as e:
            raise Sortie(3, '--donnees : JSON invalide (%s)' % e)

        par_cle = {}

        def parcourir(x, cle=None):
            if isinstance(x, dict):
                for k, v in x.items():
                    parcourir(v, k)
            elif isinstance(x, list):
                for v in x:
                    parcourir(v, cle)
            elif isinstance(x, (str, int, float)) and not isinstance(x, bool):
                vals.append(str(x))
                par_cle.setdefault(cle, []).append(' '.join(str(x).split()))
        parcourir(data)
        # Champ a modalites : il revient au moins trois fois avec au plus deux tiers de valeurs distinctes
        # (9 couleurs de vin, 5 distinctes) ; ses mots seuls en minuscules sont du vocabulaire, meme vus
        # une seule fois. Un nom propre (majuscule) n'en est jamais : il reste bloque.
        for cle, liste in par_cle.items():
            if cle is not None and len(liste) >= 3 and len(set(liste)) * 3 <= len(liste) * 2:
                categories.update(v.casefold() for v in liste if ' ' not in v and v == v.lower())
    elif ext == '.csv':
        lignes = list(csv.reader(brut.splitlines()))
        vals = [c for ligne in lignes[1:] for c in ligne]
    else:
        vals = brut.splitlines()
    compte = {}
    for v in vals:
        mot = ' '.join(v.split())
        if ' ' not in mot and mot == mot.lower():
            compte[mot.casefold()] = compte.get(mot.casefold(), 0) + 1
    vocabulaire = {c for c, n in compte.items() if n >= 2} | categories
    vocabulaire |= {' '.join(m.split()).casefold() for m in autorises}
    norm = sorted({' '.join(v.split()) for v in vals
                   if len(' '.join(v.split())) >= 4 and ' '.join(v.split()).casefold() not in vocabulaire},
                  key=len, reverse=True)
    if not norm:
        dire('NOTE : --donnees ne contient aucune valeur de quatre caracteres ou plus ; la garde ne refusera rien')
    return norm


def controler_prompt(prompt, valeurs):
    p = ' '.join(prompt.split()).casefold()
    for v in valeurs:
        # Mot entier seulement : « Pont » ne doit pas bloquer « pontage ».
        if re.search(r'(?<!\w)' + re.escape(v.casefold()) + r'(?!\w)', p):
            raise Sortie(3, 'le prompt contient une valeur des donnees : « %s » ; la paraphraser ou la retirer' % v)


def type_image(octets):
    """(mime, extension, largeur, hauteur) lus dans l'en-tete ; None si ce n'est ni PNG, ni JPEG, ni WebP lisible."""
    if octets[:8] == b'\x89PNG\r\n\x1a\n' and octets[12:16] == b'IHDR' and len(octets) >= 24:
        w, h = struct.unpack('>II', octets[16:24])
        return 'image/png', 'png', w, h
    if octets[:3] == b'\xff\xd8\xff':
        i = 2
        while i + 9 < len(octets):
            if octets[i] != 0xFF:
                return None
            m = octets[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            n = struct.unpack('>H', octets[i + 2:i + 4])[0]
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack('>HH', octets[i + 5:i + 9])
                return 'image/jpeg', 'jpg', w, h
            i += 2 + n
        return None
    if octets[:4] == b'RIFF' and octets[8:12] == b'WEBP' and len(octets) >= 30:
        c = octets[12:16]
        if c == b'VP8X':
            w = 1 + int.from_bytes(octets[24:27], 'little'); h = 1 + int.from_bytes(octets[27:30], 'little')
        elif c == b'VP8 ':
            w, h = struct.unpack('<HH', octets[26:30]); w &= 0x3FFF; h &= 0x3FFF
        elif c == b'VP8L':
            b = int.from_bytes(octets[21:25], 'little'); w = (b & 0x3FFF) + 1; h = ((b >> 14) & 0x3FFF) + 1
        else:
            return None
        return 'image/webp', 'webp', w, h
    return None


def lire_refs(refs, sortie, modele):
    racine = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(sortie)), 'refs'))
    out, compte = [], {}
    for r in refs:
        role, sep, chemin = r.partition(':')
        if not sep or role not in ROLES:
            raise Sortie(3, '--ref %r : forme <role>:<fichier>, role parmi %s' % (r, ', '.join(ROLES)))
        reel = os.path.realpath(chemin)
        if os.path.commonpath([reel, racine]) != racine:
            raise Sortie(3, '--ref %s : hors de %s (seules les references posees dans refs/ de la variante sortent)' % (chemin, racine))
        try:
            octets = open(reel, 'rb').read()
        except OSError as e:
            raise Sortie(3, '--ref %s : %s' % (chemin, e))
        t = type_image(octets)
        if not t or t[0] not in ('image/png', 'image/jpeg'):
            raise Sortie(3, '--ref %s : ni PNG ni JPEG lisible' % chemin)
        compte[role] = compte.get(role, 0) + 1
        out.append({'role': role, 'chemin': chemin, 'mime': t[0], 'octets': octets, 'sha256': hashlib.sha256(octets).hexdigest()})
    total, par_role = MODELES[modele]['refs']
    if out and total is None:
        dire('NOTE : %s n est pas optimise pour plusieurs references (documentation) ; nombre maximal non documente' % modele)
    if total is not None and len(out) > total:
        raise Sortie(3, '%d references : %s en admet %d' % (len(out), modele, total))
    for role, n in compte.items():
        lim = par_role.get(role)
        if lim is not None and n > lim:
            raise Sortie(3, '%d references de role %s : %s en admet %d' % (n, role, modele, lim))
        if lim is None and total is not None:
            dire('NOTE : role %s sans limite documentee pour %s ; passe comme image avec sa consigne textuelle' % (role, modele))
    return out


def point_acces(url):
    if url is None:
        return HOTE
    u = urllib.parse.urlsplit(url)
    if (u.scheme, u.hostname) == ('https', 'generativelanguage.googleapis.com') or \
            (u.scheme == 'http' and u.hostname in ('127.0.0.1', 'localhost')):
        return url.rstrip('/')
    raise Sortie(3, '--point-acces %s refuse : seul generativelanguage.googleapis.com, ou un faux serveur local en http' % url)


def entetes(cle_env):
    h = {'Content-Type': 'application/json', 'Api-Revision': REVISION}
    if cle_env:
        cle = os.environ.get(cle_env, '').strip()
        if not cle:
            raise Sortie(2, 'variable d environnement %s absente ou vide : pas d acces' % cle_env)
        h['x-goog-api-key'] = cle
    return h


# ---------- HTTP ----------

def appeler(methode, url, h, corps, delai):
    """(code HTTP, corps JSON ou None, Retry-After). Leve Sortie(2) sur refus du proxy, Sortie(1) sur delai."""
    req = urllib.request.Request(url, data=corps, headers=h, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=delai) as rep:
            return rep.status, lire_json(rep.read()), None
    except urllib.error.HTTPError as e:
        return e.code, lire_json(e.read()), e.headers.get('Retry-After')
    except urllib.error.URLError as e:
        raison = str(e.reason)
        if re.search(r'Tunnel connection failed: (403|407)', raison):
            raise Sortie(2, 'refus du proxy pour %s (%s) : pas d acces depuis cet environnement' % (urllib.parse.urlsplit(url).hostname, raison))
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise Sortie(1, 'delai de %s s depasse' % delai)
        raise Sortie(1, 'reseau : %s' % raison)
    except (socket.timeout, TimeoutError):
        raise Sortie(1, 'delai de %s s depasse' % delai)
    except (OSError, http.client.HTTPException) as e:
        raise Sortie(1, 'reseau : connexion interrompue (%s)' % e)


def lire_json(octets):
    try:
        return json.loads(octets.decode('utf-8')) if octets else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def message_erreur(j):
    """(code, message) d'une erreur. La doc donne {error: {code, message}} avec un code en snake_case ; l'API
    reelle a rendu, le 02.12.2026, une liste [{error: {code: 403, status: PERMISSION_DENIED, ...}}] :
    les deux formes sont lues, le statut remplacant un code numerique."""
    if isinstance(j, list) and j and isinstance(j[0], dict):
        j = j[0]
    e = j.get('error') if isinstance(j, dict) else None
    if isinstance(e, dict):
        code = e.get('code', '')
        if isinstance(code, int) and e.get('status'):
            code = e['status']
        return str(code).lower(), str(e.get('message', ''))[:500]
    return '', 'corps d erreur illisible'


# ---------- sous-commandes ----------

def cmd_verifier(a):
    base, h = point_acces(a.point_acces), entetes(a.cle_env)
    h.pop('Content-Type')
    code, j, _ = appeler('GET', '%s/v1beta/models/%s' % (base, urllib.parse.quote(a.modele)), h, None, a.delai_max)
    if code == 200 and isinstance(j, dict) and j.get('name'):
        print('acces : oui ; modele %s (%s)' % (j.get('name'), j.get('displayName', 'sans nom affiche')))
        return 0
    c, m = message_erreur(j)
    if code in (401, 402, 403):
        raise Sortie(2, 'HTTP %d %s %s' % (code, c, m))
    raise Sortie(1, 'HTTP %d %s %s' % (code, c, m or 'reponse illisible'))


def extraire_image(j):
    """(octets, type, textes) de la premiere image d'un model_output ; Sortie(1) avec la raison sinon."""
    if not isinstance(j, dict):
        raise Sortie(1, 'reponse illisible (pas du JSON)')
    statut = j.get('status')
    textes, images = [], []
    for step in j.get('steps') or []:
        if isinstance(step, dict) and step.get('type') == 'model_output':
            for c in step.get('content') or []:
                if isinstance(c, dict) and c.get('type') == 'image' and c.get('data'):
                    images.append(c)
                elif isinstance(c, dict) and c.get('type') == 'text':
                    textes.append(str(c.get('text', ''))[:300])
    erreurs = ['%s %s' % (e.get('code', ''), e.get('message', '')) for e in j.get('errors') or [] if isinstance(e, dict)]
    if statut != 'completed' or not images:
        raise Sortie(1, 'statut %s, %d image(s) ; erreurs : %s ; texte du modele : %s'
                     % (statut, len(images), '; '.join(erreurs) or 'aucune', ' / '.join(textes) or 'aucun'))
    try:
        octets = base64.b64decode(images[0]['data'], validate=True)
    except (binascii.Error, ValueError) as e:
        raise Sortie(1, 'image non decodable (base64 : %s)' % e)
    t = type_image(octets)
    if not t or t[2] <= 0 or t[3] <= 0:
        raise Sortie(1, 'image recue illisible (ni PNG, ni JPEG, ni WebP valide)')
    declare = images[0].get('mime_type')
    if declare and declare != t[0]:
        raise Sortie(1, 'type declare %s, octets de type %s' % (declare, t[0]))
    return octets, t, textes


def cmd_generer(a):
    if a.modele not in MODELES:
        raise Sortie(3, 'modele %s inconnu ; documentes : %s' % (a.modele, ', '.join(MODELES)))
    m = MODELES[a.modele]
    if a.taille not in m['prix']:
        raise Sortie(3, 'taille %s non documentee pour %s (%s)' % (a.taille, a.modele, ', '.join(m['prix'])))
    if a.format and (m['ratios'] is None or a.format not in m['ratios']):
        raise Sortie(3, '--format %s non documente pour %s%s' % (a.format, a.modele, ' (%s)' % ', '.join(m['ratios']) if m['ratios'] else ''))
    if not 1 <= a.tirages <= 8:
        raise Sortie(3, '--tirages %d : entre 1 et 8' % a.tirages)
    try:
        prompt = open(a.prompt, encoding='utf-8').read().strip()
    except (OSError, UnicodeDecodeError) as e:
        raise Sortie(3, '--prompt illisible : %s' % e)
    if not prompt:
        raise Sortie(3, '--prompt vide')
    controler_prompt(prompt, valeurs_donnees(a.donnees, a.autoriser or ()))
    refs = lire_refs(a.ref or [], a.sortie, a.modele)
    base, h = point_acces(a.point_acces), entetes(a.cle_env)
    parent = os.path.dirname(os.path.abspath(a.sortie))
    if not os.path.isdir(parent):
        raise Sortie(3, 'dossier parent de --sortie absent : %s' % parent)
    os.makedirs(a.sortie, exist_ok=True)
    journal = a.journal or os.path.join(parent, 'journal-images.jsonl')
    ident = re.sub(r'[^\w-]+', '-', os.path.splitext(os.path.basename(a.prompt))[0]).strip('-') or 'image'

    contenu = [{'type': 'text', 'text': prompt}]
    for k, r in enumerate(refs, 1):
        contenu.append({'type': 'text', 'text': ROLES[r['role']] % k})
        contenu.append({'type': 'image', 'mime_type': r['mime'], 'data': base64.b64encode(r['octets']).decode('ascii')})
    fmt = {'type': 'image', 'image_size': a.taille}
    if a.format:
        fmt['aspect_ratio'] = a.format
    # store=false : sans lui, l'API garde requete et reponse (55 jours en tier payant).
    corps = json.dumps({'model': a.modele, 'input': contenu, 'response_format': fmt, 'store': False}).encode('utf-8')

    faits, echecs = [], []
    for k in range(1, a.tirages + 1):
        debut, ligne = time.time(), {
            'date': datetime.datetime.now().astimezone().isoformat(timespec='seconds'), 'modele': a.modele, 'prompt': prompt,
            'references': [{'role': r['role'], 'chemin': r['chemin'], 'sha256': r['sha256']} for r in refs],
            'autorises': list(a.autoriser or []), 'tirage': k, 'tirages': a.tirages, 'taille': a.taille, 'format': a.format, 'http': None, 'statut': None,
            'fichier': None, 'cout_estime_usd': 0.0, 'cout_note': 'sortie seule ; reflexion et entree non chiffrees'}
        try:
            for essai in range(4):
                code, j, apres = appeler('POST', base + '/v1beta/interactions', h, corps, a.delai_max)
                ligne['http'] = code
                if code == 429 or 500 <= code < 600:
                    c, msg = message_erreur(j)
                    if essai == 3:
                        raise Sortie(1, 'HTTP %d %s %s, apres trois reprises' % (code, c, msg))
                    attente = 2 ** (essai + 1)
                    if apres and apres.isdigit():
                        attente = min(60, max(attente, int(apres)))
                    dire('tirage %d : HTTP %d %s, reprise %d/3 dans %d s' % (k, code, c, essai + 1, attente))
                    time.sleep(attente)
                    continue
                break
            c, msg = message_erreur(j)
            if code in (401, 402, 403):
                raise Sortie(2, 'HTTP %d %s %s' % (code, c, msg))
            if code != 200:
                raise Sortie(1, ('refus : ' if c in BLOQUE else '') + 'HTTP %d %s %s' % (code, c, msg))
            octets, t, textes = extraire_image(j)
            ligne['cout_estime_usd'] = m['prix'][a.taille]
            chemin = os.path.join(a.sortie, '%s-t%d.%s' % (ident, k, t[1]))
            with open(chemin, 'wb') as f:
                f.write(octets)
            ligne.update(statut='completed', fichier=chemin, dimensions=[t[2], t[3]], type=t[0])
            if a.format:
                rw, rh = (int(x) for x in a.format.split(':'))
                if abs((t[2] / t[3]) / (rw / rh) - 1) > 0.03:
                    ligne['ecart_format'] = '%dx%d pour %s' % (t[2], t[3], a.format)
                    dire('NOTE tirage %d : %dx%d ne suit pas le rapport demande %s' % (k, t[2], t[3], a.format))
            faits.append(chemin)
            print('%s : %dx%d %s%s' % (chemin, t[2], t[3], t[0], ' ; texte du modele : ' + ' / '.join(textes) if textes else ''))
        except Sortie as e:
            ligne['statut'] = 'code %d : %s' % (e.code, e)
            if e.code == 2:
                raise
            echecs.append('tirage %d : %s' % (k, e))
            dire('ECHEC tirage %d : %s' % (k, e))
        finally:
            ligne['duree_s'] = round(time.time() - debut, 1)
            with open(journal, 'a', encoding='utf-8') as f:
                f.write(json.dumps(ligne, ensure_ascii=False) + '\n')
    print('%d tirage(s) sur %d ; cout estime %.4f USD (sortie seule) ; journal : %s'
          % (len(faits), a.tirages, len(faits) * m['prix'][a.taille], journal))
    if echecs:
        raise Sortie(1, '%d tirage(s) en echec' % len(echecs))
    return 0


def cmd_tirages(a):
    from PIL import Image, ImageDraw
    if not os.path.isdir(a.dossier):
        raise Sortie(3, 'dossier absent : %s' % a.dossier)
    noms = sorted(n for n in os.listdir(a.dossier) if re.search(r'-t\d+\.(png|jpg|webp)$', n))
    if not noms:
        raise Sortie(3, 'aucun tirage <id>-t<k>.png|jpg|webp dans %s' % a.dossier)
    try:
        fx, fy, fl, fh = [float(v) for v in a.zone.split(',')]
    except ValueError:
        raise Sortie(3, '--zone %r : quatre fractions fx,fy,fl,fh' % a.zone)
    if not (0 <= fx < 1 and 0 <= fy < 1 and 0 < fl <= 1 - fx and 0 < fh <= 1 - fy):
        raise Sortie(3, '--zone %s sort de l image' % a.zone)
    vign, cote, marge, legende = [], 480, 16, 28
    decoupes = os.path.join(a.dossier, 'decoupes')
    os.makedirs(decoupes, exist_ok=True)
    for n in noms:
        im = Image.open(os.path.join(a.dossier, n)).convert('RGBA')
        v = im.copy(); v.thumbnail((cote, cote), Image.Resampling.LANCZOS); vign.append((n, v))
        x, y, w, h = round(fx * im.width), round(fy * im.height), round(fl * im.width), round(fh * im.height)
        d = im.crop((x, y, x + w, y + h)).resize((w * 2, h * 2), Image.Resampling.LANCZOS)
        cible = os.path.join(decoupes, os.path.splitext(n)[0] + '-200.png')
        d.save(cible)
        print(cible)
    cols = min(4, len(vign)); rangs = (len(vign) + cols - 1) // cols
    planche = Image.new('RGB', (cols * (cote + marge) + marge, rangs * (cote + marge + legende) + marge), (236, 236, 236))
    dessin = ImageDraw.Draw(planche)
    for i, (n, v) in enumerate(vign):
        x = marge + (i % cols) * (cote + marge); y = marge + (i // cols) * (cote + marge + legende)
        fond = Image.new('RGB', v.size, (255, 255, 255)); fond.paste(v, mask=v.split()[3])
        planche.paste(fond, (x, y))
        dessin.text((x, y + cote + 6), n, fill=(40, 40, 40))
    cible = os.path.join(a.dossier, 'planche-contact.png')
    planche.save(cible)
    print('%s : %d tirages ; decoupes a 200 %% de la zone %s dans %s' % (cible, len(noms), a.zone, decoupes))
    return 0


def decaler(m, r):
    """Dilatation d'un masque booleen de r pixels (voisinage en croix, iteree)."""
    for _ in range(r):
        d = m.copy()
        d[1:] |= m[:-1]; d[:-1] |= m[1:]; d[:, 1:] |= m[:, :-1]; d[:, :-1] |= m[:, 1:]
        m = d
    return m


def cmd_detourer(a):
    import numpy as np
    from PIL import Image
    m = re.fullmatch(r'#?([0-9a-fA-F]{6})', a.fond)
    if not m:
        raise Sortie(3, '--fond %r : hex #rrggbb attendu' % a.fond)
    if not 0 < a.tolerance < 128:
        raise Sortie(3, '--tolerance %s : entre 1 et 127' % a.tolerance)
    try:
        im = Image.open(a.png).convert('RGB')
    except OSError as e:
        raise Sortie(3, 'image illisible : %s' % e)
    fond = np.array([int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)], float)
    px = np.asarray(im, float)
    ecart = np.abs(px - fond).max(-1)
    bord = np.concatenate([ecart[0], ecart[-1], ecart[:, 0], ecart[:, -1]])
    part = float((bord <= a.tolerance).mean())
    if part < 0.5:
        raise Sortie(1, 'seuls %.0f %% des pixels du bord sont du fond %s a %s pres : fond non uni, ou autre couleur'
                     % (part * 100, a.fond, a.tolerance))
    # Le fond est la region de couleur de fond reliee au bord : un reflet de meme couleur au milieu de
    # l'objet reste opaque.
    candidat = ecart <= a.tolerance
    region = np.zeros_like(candidat)
    region[0] = candidat[0]; region[-1] = candidat[-1]; region[:, 0] |= candidat[:, 0]; region[:, -1] |= candidat[:, -1]
    while True:
        d = decaler(region, 1) & candidat
        if (d == region).all():
            break
        region = d
    # Bande de crenelage (deux px autour du fond) : alpha = ecart au fond / ecart du pixel d'objet le plus
    # franc du voisinage 5x5 ; sans cela, les pixels melanges restent opaques et font un halo clair.
    bande = decaler(region, 2) & ~region
    ref = np.zeros_like(ecart)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            ref = np.maximum(ref, np.roll(np.roll(ecart, dy, 0), dx, 1))
    alpha = np.ones(ecart.shape)
    alpha[region] = 0
    alpha[bande] = np.clip(ecart[bande] / np.maximum(ref[bande], 1e-6), 0, 1)
    # Retirer la teinte du fond des pixels de bord (sinon halo de la couleur du fond sur l'interface).
    a3 = alpha[..., None]
    pur = np.where(a3 > 0, (px - (1 - a3) * fond) / np.maximum(a3, 1e-6), 0)
    rgba = np.dstack([np.clip(pur, 0, 255), alpha * 255]).round().astype(np.uint8)
    cible = a.sortie or os.path.splitext(a.png)[0] + '-detoure.png'
    Image.fromarray(rgba, 'RGBA').save(cible)
    print('%s : %.1f %% transparent, %.1f %% en bord doux (fond %s, tolerance %s)'
          % (cible, (alpha == 0).mean() * 100, ((alpha > 0) & (alpha < 1)).mean() * 100, a.fond, a.tolerance))
    return 0


class Arguments(argparse.ArgumentParser):
    """Une commande mal formee est une entree refusee (3) : le code 2 d'argparse se lirait « pas d'acces »."""
    def error(self, message):
        self.print_usage(sys.stderr)
        dire('ENTREE REFUSEE : %s' % message)
        sys.exit(3)


def main():
    p = Arguments(description=__doc__.split('\n')[0])
    s = p.add_subparsers(dest='cmd', required=True)
    v = s.add_parser('verifier')
    v.add_argument('--modele', default='gemini-nano-banana-2.1')
    g = s.add_parser('generer')
    g.add_argument('--modele', required=True); g.add_argument('--prompt', required=True)
    g.add_argument('--tirages', type=int, required=True); g.add_argument('--taille', required=True, choices=['1K', '2K'])
    g.add_argument('--donnees', required=True); g.add_argument('--ref', action='append', metavar='ROLE:PNG')
    g.add_argument('--sortie', required=True); g.add_argument('--format', metavar='RAPPORT')
    g.add_argument('--journal')
    g.add_argument('--autoriser', action='append', metavar='MOT',
                   help='mot du vocabulaire a ne pas bloquer (repetable, ecrit au journal)')
    for x, delai in ((v, 30), (g, 120)):
        x.add_argument('--delai-max', type=float, default=delai, help='secondes par requete (%d)' % delai)
        x.add_argument('--cle-env', metavar='NOM', help='variable d environnement qui porte la cle (poste Windows)')
        x.add_argument('--point-acces', metavar='URL', help='banc seulement : faux serveur http://127.0.0.1:<port>')
    t = s.add_parser('tirages'); t.add_argument('dossier')
    t.add_argument('--zone', default='0.25,0.25,0.5,0.5', help='decoupe en fractions fx,fy,fl,fh (centre par defaut)')
    d = s.add_parser('detourer'); d.add_argument('png'); d.add_argument('--fond', required=True)
    d.add_argument('--tolerance', type=float, default=12); d.add_argument('--sortie')
    a = p.parse_args()
    try:
        code = {'verifier': cmd_verifier, 'generer': cmd_generer, 'tirages': cmd_tirages, 'detourer': cmd_detourer}[a.cmd](a)
    except Sortie as e:
        api = a.cmd in ('verifier', 'generer')
        dire('%s : %s' % ({1: 'ERREUR API' if api else 'ERREUR', 2: 'PAS D ACCES', 3: 'ENTREE REFUSEE'}.get(e.code, 'ERREUR'), e))
        code = e.code
    sys.exit(code)


if __name__ == '__main__':
    main()
