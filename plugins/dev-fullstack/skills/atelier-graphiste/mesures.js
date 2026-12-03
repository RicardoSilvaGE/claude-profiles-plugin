// mesures.js -- skill atelier-graphiste, version 3.0 (02.12.2026), teste sous Chrome sans fenetre (Linux).
// Mesure une planche de variantes ou chaque cadre d'ecran porte data-ecran="V1 accueil".
// Usage : copier ce fichier a cote de la planche et ajouter en fin de <body> :
//   <script src="mesures.js"></script>
// puis : chrome --headless=new --user-data-dir=<tmp> --virtual-time-budget=5000 --dump-dom "file:///<planche>.html"
// et lire le JSON du <pre id="mesures"> (masque : absent du PNG).
// Passe etroite : ajouter ?largeur=360 a l'URL ; seuls les cadres de telephone (360 a 430 px) sont retrecis.
// Plateforme : ?plateforme=android|ios, sinon l'attribut data-plateforme de <html> (gabarit-variante.html) ;
// ciblesSous48 n'est calcule que sur android.
// Angles morts : un controle dessine en <div> sans role, tabindex ni cursor:pointer ; le texte contenu
// dans une image ; le texte pose sur une image, un degrade ou un trace SVG (liste aEchantillonner, a
// mesurer sur les pixels du rendu) ; un texte pose en position absolue sur une image prend pour fond celui
// de ses ancetres, pas l'image : le mesurer aussi par pixels.py contraste.
//
// 3.0 ajoute, par cadre, sans rien retirer de la 2.0 :
//   fond         couleur de fond calculee du cadre (hex, oklch), pour comparer les variantes ; information.
//   horsJetons   [element, propriete, valeur, occurrences] : couleur (texte, fond, bordure, remplissage,
//                trait, arret de degrade), premiere famille de police, rayon, couche d'ombre absents des
//                variables --* de :root (jetons.css). Exclus : [data-asset] et son contenu, img, canvas,
//                video, barres du gabarit. Couleurs comparees canal a +-2 apres composition de l'alpha sur
//                le fond reel (brutes, alpha a +-0,02, quand ce fond est une image) ; rayon admis s'il vaut
//                un --rayon-* a 0,5 px pres ou fait une capsule (>= moitie du petit cote, ou 50 %).
//   heros        sur le cadre data-vitrine : [data-heros] ; texte -> plus grande taille de ses textes /
//                --taille-corps (seuil 2,5) ; image -> part de la hauteur du cadre qu'il occupe au-dessus
//                du pli (sans seuil : a caler sur l'essai, la 2.6 ne disant pas comment mesurer un heros image).
//   finition     un tableau par code de references/finition.md, chacun de [element, valeur trouvee].
//   zonesSysteme cible ou texte non decoratif dont la boite touche [data-barre-etat] ou [data-barre-gestes].
//   ciblesSous48 sur android seulement ; dit, pas defaut (WCAG : 24).
//   barresSysteme teinte des barres posee par le gabarit et d'ou elle vient (information).
// Heuristiques de finition, declarees (chacune peut se tromper ; un ecart voulu se dit dans la note) :
//   F-A1 element a chiffres dans une liste (li, tr, td, role list/row/cell) ou une tuile (ancetre a fond ou
//        bordure et rayon, plus petit que la moitie du cadre), sans tabular-nums ; le heros est marque.
//   F-A2 texte de 20 px ou plus sur plusieurs lignes (rectangles de lignes) sans text-wrap balance.
//   F-A4 text-transform uppercase, ou texte de deux lettres ou plus tout en capitales, a interlettrage <= 0.
//   F-A5 interligne / taille > 1,2 des 40 px ; < 1,4 pour le corps (moins de 20 px, plusieurs lignes) ;
//        line-height normal compte pour 1,2.
//   F-A6 graisse < 400 sous 20 px.   F-A8 troisieme famille rendue et suivantes (textes, barres exclues).
//   F-A9 sous 11 px ; sous 12 px pour un texte de plus de 24 caracteres (contenu qu'on lit).
//   F-A10 « ... », guillemet droit (" ou '), espace ordinaire entre un nombre et une unite courante.
//   F-B6 degrade (background-image) sans « in oklch » ni « in oklab ».
//   F-C1 enfant direct pose a la meme marge m (<= 24 px) en haut et a gauche d'un parent arrondi : rayon
//        attendu max(0, R - m) a 1 px pres ; coin haut-gauche seulement.
//   F-C3 corner-shape autre que round, sur android.
//   F-C4 bordure opaque (alpha >= 0,9) et ombre forte (une couche d'alpha >= 0,15 et de flou >= 8 px).
//   F-D1 box-shadow d'une seule couche, ou couche d'alpha > 0,25.
//   F-D2 direction (decalage x, y) differente de plus de 30 degres de la direction majoritaire ; flou plus
//        grand avec une opacite plus grande que celle d'une ombre plus floue (l'elevation est lue au flou).
//   F-D3 couche d'ombre noire pure quand le fond du cadre est colore (ecart max-min des canaux > 20).
//   F-D5 sixieme box-shadow distincte et suivantes.
//   F-E3 icones (svg en ligne, img .svg) : tailles hors 16, 20, 24 (28 a 40 dans un bouton sur android),
//        traits effectifs mêlés (ecart > 0,25 px), plus d'un jeu (lucide, material, phosphor dans le chemin
//        ou la classe).
//   F-F1 « lorem », « ipsum », « item 1 », « test », « xxx » dans un texte, une valeur ou un placeholder.
//   F-F4 img dont le ratio affiche s'ecarte de plus de 2 % du ratio naturel, en object-fit fill.
addEventListener('load', async () => {
  await document.fonts.ready;
  const params = new URLSearchParams(location.search);
  const largeur = +params.get('largeur') || 0;
  const plateforme = params.get('plateforme') || document.documentElement.dataset.plateforme || '';
  if (largeur) {
    document.querySelectorAll('[data-ecran]').forEach(e => {
      const w = e.getBoundingClientRect().width;
      if (w >= 360 && w <= 430) e.style.width = e.style.minWidth = e.style.maxWidth = largeur + 'px';
    });
    await document.fonts.ready; // la mise en page se recalcule a la premiere lecture de boite
  }

  // Couleurs : toute syntaxe CSS (rgb, hex, oklch...) passe par un pixel de canvas.
  const pixel = document.createElement('canvas');
  pixel.width = pixel.height = 1;
  const pctx = pixel.getContext('2d', { willReadFrequently: true });
  const cache = new Map();
  const TEMOIN = '#010203';
  const couleur = s => {
    if (!s || s === 'none' || s.startsWith('url')) return null;
    if (cache.has(s)) return cache.get(s);
    pctx.fillStyle = TEMOIN;
    pctx.fillStyle = s;
    let v = null;
    if (pctx.fillStyle !== TEMOIN || s.replace(/\s/g, '') === 'rgb(1,2,3)') {
      pctx.clearRect(0, 0, 1, 1);
      pctx.fillRect(0, 0, 1, 1);
      const d = pctx.getImageData(0, 0, 1, 1).data;
      v = [d[0], d[1], d[2], d[3] / 255];
    }
    cache.set(s, v);
    return v;
  };
  const melange = (dessus, dessous) => [0, 1, 2].map(i => dessus[3] * dessus[i] + (1 - dessus[3]) * dessous[i]).concat(1);
  const lum = c => c.slice(0, 3).map(v => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

  // Fond reel sous un element : fonds translucides composes jusqu'au premier fond opaque.
  const fond = el => {
    const couches = [];
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== 'none') return { cause: 'image ou degrade', el: e };
      const c = couleur(s.backgroundColor);
      if (c && c[3] > 0) {
        couches.push(c);
        if (c[3] >= 0.999) return { c: couches.reduceRight((dessous, dessus) => melange(dessus, dessous)), el: e };
      }
    }
    couches.push([255, 255, 255, 1]);
    return { c: couches.reduceRight((dessous, dessus) => melange(dessus, dessous)), el: null };
  };
  // Texte SVG : la forme pleine qui le precede et couvre son centre sert de fond.
  const fondSvg = el => {
    const svg = el.ownerSVGElement || el.closest('svg');
    const b = el.getBoundingClientRect(), cx = b.x + b.width / 2, cy = b.y + b.height / 2;
    let dessous = null;
    svg.querySelectorAll('rect,circle,ellipse,path,polygon').forEach(f => {
      if (!(f.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)) return;
      const r = f.getBoundingClientRect();
      if (cx >= r.left && cx <= r.right && cy >= r.top && cy <= r.bottom) dessous = f;
    });
    if (!dessous) return fond(svg);
    const fs = getComputedStyle(dessous), c = couleur(fs.fill);
    if (!c || c[3] < 1 || +fs.fillOpacity < 1 || +fs.opacity < 1 || /path|polygon/i.test(dessous.tagName))
      return { cause: 'forme SVG', el: dessous };
    return { c, el: dessous };
  };
  const opacite = (el, jusqua) => {
    let o = 1;
    for (let e = el; e && e !== jusqua; e = e.parentElement) o *= +getComputedStyle(e).opacity;
    return o;
  };

  // Polices : largeur mesuree a la graisse et au style reels, comparee aux replis generiques.
  const ctx = document.createElement('canvas').getContext('2d');
  const larg = police => { ctx.font = police; return ctx.measureText('Hamburgefonstiv 0123').width; };
  const GENERIQUES = /^(serif|sans-serif|monospace|cursive|fantasy|system-ui|ui-\w+|math|emoji)$/;
  const rendue = (fam, s) => {
    if (GENERIQUES.test(fam.replace(/["']/g, ''))) return true;
    const p = `${s.fontStyle} ${s.fontWeight} 40px `;
    return larg(p + fam + ',monospace') !== larg(p + 'monospace') || larg(p + fam + ',serif') !== larg(p + 'serif');
  };

  const boite = b => [b.x, b.y, b.width, b.height].map(Math.round);
  const nomDe = el => {
    const classe = typeof el.className === 'string' ? el.className : (el.className && el.className.baseVal) || '';
    return el.tagName.toLowerCase() + (classe ? '.' + classe.split(' ')[0] : '') + ' « ' + el.textContent.trim().slice(0, 24) + ' »';
  };
  const CIBLE = 'a[href],button,input:not([type=hidden]),select,textarea,summary,label[for],[role=button],[role=link],'
    + '[role=tab],[role=switch],[role=checkbox],[role=radio],[role=menuitem],[tabindex]:not([tabindex="-1"]),[onclick]';
  const CHAMP = 'input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range]),select,textarea';

  // ---------- 3.0 : jetons de :root, resolus par une sonde (var() et rem calcules par le navigateur) ----------
  const BARRES = '[data-barre-etat],[data-barre-gestes]';
  const HORS_JETONS = '[data-asset],img,canvas,video,' + BARRES;
  const racine = getComputedStyle(document.documentElement);
  const noms = [...racine].filter(p => p.startsWith('--'));
  const sonde = document.createElement('div');
  sonde.style.cssText = 'position:absolute;visibility:hidden;color:rgb(1,2,3)';
  const sondeIn = document.createElement('div');
  sonde.appendChild(sondeIn);
  document.body.appendChild(sonde);
  const resolu = (prop, nom) => { sondeIn.style.cssText = ''; sondeIn.style.setProperty(prop, `var(${nom})`); return getComputedStyle(sondeIn).getPropertyValue(prop); };
  const premiere = f => f.split(',')[0].trim().replace(/^["']|["']$/g, '').toLowerCase();
  // Couches d'une ombre calculee : virgules hors parentheses.
  const couchesDe = v => {
    if (!v || v === 'none') return [];
    const out = []; let prof = 0, cur = '';
    for (const ch of v) { prof += (ch === '(') - (ch === ')'); if (ch === ',' && !prof) { out.push(cur.trim()); cur = ''; } else cur += ch; }
    if (cur.trim()) out.push(cur.trim());
    return out;
  };
  const jetons = { couleurs: [], polices: [], rayons: [], ombres: new Set() };
  noms.forEach(nom => {
    const c = resolu('color', nom);
    if (c && c.replace(/\s/g, '') !== 'rgb(1,2,3)') { const v = couleur(c); if (v) jetons.couleurs.push([nom, v]); }
    if (/^--police/.test(nom)) jetons.polices.push(premiere(racine.getPropertyValue(nom)));
    if (/^--rayon/.test(nom)) { const r = parseFloat(resolu('border-top-left-radius', nom)); if (!isNaN(r)) jetons.rayons.push(r); }
    if (/^--ombre/.test(nom)) couchesDe(resolu('box-shadow', nom)).forEach(k => jetons.ombres.add(k.replace(/\s+/g, ' ')));
  });
  const corpsPx = noms.includes('--taille-corps') ? parseFloat(resolu('font-size', '--taille-corps')) : NaN;
  sonde.remove();
  const memeCouleur = (c, t, dessous) => {
    if (dessous) { const a = melange(c, dessous), b = melange(t, dessous); return a.slice(0, 3).every((v, i) => Math.abs(v - b[i]) <= 2); }
    return c.slice(0, 3).every((v, i) => Math.abs(v - t[i]) <= 2) && Math.abs(c[3] - t[3]) <= 0.02;
  };
  const jetonCouleur = (c, dessous) => jetons.couleurs.some(([, t]) => memeCouleur(c, t, dessous));
  const COULEURS_CSS = /(?:rgba?|oklch|oklab|lab|lch|hsla?|hwb|color)\([^()]*\)|#[0-9a-f]{3,8}\b/gi;
  // sRGB 0-255 -> OKLCH (matrices OKLab de B. Ottosson), pour comparer les fonds des variantes.
  const oklch = c => {
    const [r, g, b] = c.slice(0, 3).map(v => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
    const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    return [+L.toFixed(3), +Math.hypot(A, B).toFixed(3), +((Math.atan2(B, A) * 180 / Math.PI + 360) % 360).toFixed(1)];
  };
  const hex = c => '#' + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  // Couche d'ombre calculee -> {couleur, x, y, flou, inset}.
  const couche = k => {
    const col = (k.match(COULEURS_CSS) || [])[0];
    const n = k.replace(COULEURS_CSS, '').match(/-?[\d.]+px/g) || [];
    return { c: col ? couleur(col) : null, x: parseFloat(n[0]) || 0, y: parseFloat(n[1]) || 0, flou: parseFloat(n[2]) || 0, inset: /inset/.test(k) };
  };
  const lignes = el => {
    const tops = new Set();
    [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).forEach(n => {
      const g = document.createRange(); g.selectNodeContents(n);
      [...g.getClientRects()].forEach(x => x.height && tops.add(Math.round(x.top)));
    });
    return tops.size;
  };
  const textePropre = el => [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  const UNITES = '%|€|CHF|Fr\\.|kg|g|km|m|cm|mm|h|min|s|ms|°C|°|kWh|kW|W|V|A|L|l|ml|cl|Mo|Go|Ko|px|dp|ans?|jours?|mois|pts?';
  const ESPACE_UNITE = new RegExp('\\d (?:' + UNITES + ')(?![\\p{L}\\d])', 'u');
  const REMPLISSAGE = /\b(lorem|ipsum|item \d+|test|x{3,})\b/i;
  const ICONES = [['lucide', /lucide/i], ['material', /material/i], ['phosphor', /phosphor/i]];

  const out = [];
  document.querySelectorAll('[data-ecran]').forEach(ecran => {
    const E = ecran.getBoundingClientRect();
    const r = {
      ecran: ecran.dataset.ecran, boite: boite(E), contraste: [], contrasteNonTexte: [], aEchantillonner: [],
      deborde: [], horsCadre: [], chevauche: [], ciblesSous24: [], ciblesSous44: [], polices: {}, couleursTexte: [],
      sousLePli: { elements: 0, coupesParLeBas: [] },
      plateforme: plateforme || null, fond: null, horsJetons: [], heros: null, zonesSysteme: [],
      ciblesSous48: plateforme === 'android' ? [] : null, barresSysteme: [],
      finition: Object.fromEntries(['F-A1', 'F-A2', 'F-A4', 'F-A5', 'F-A6', 'F-A8', 'F-A9', 'F-A10', 'F-B6', 'F-C1', 'F-C3',
        'F-C4', 'F-D1', 'F-D2', 'F-D3', 'F-D5', 'F-E3', 'F-F1', 'F-F4'].map(k => [k, []])),
    };
    const ff = r.finition;
    // Fond du cadre : information pour comparer les variantes.
    const fc = fond(ecran);
    if (fc.cause) {
      const dessous = fond(ecran.parentElement);
      r.fond = { cause: fc.cause, sousLImage: dessous.c ? hex(dessous.c) : null };
    } else r.fond = { hex: hex(fc.c), oklch: oklch(fc.c) };
    const colore = fc.c && Math.max(...fc.c.slice(0, 3)) - Math.min(...fc.c.slice(0, 3)) > 20;
    if (!noms.length) r.horsJetons.push(['(aucun jeton)', 'jetons.css', 'aucune variable --* sur :root : jetons.css absent ou non charge', 1]);
    const vus = new Map();
    const horsJeton = (el, prop, val) => {
      const k = prop + '|' + val;
      if (vus.has(k)) vus.get(k)[3]++;
      else { const ligne = [nomDe(el), prop, val, 1]; vus.set(k, ligne); r.horsJetons.push(ligne); }
    };
    const barres = [...ecran.querySelectorAll(BARRES)].map(b => [b, b.getBoundingClientRect()]);
    barres.forEach(([b]) => r.barresSysteme.push([b.hasAttribute('data-barre-etat') ? 'barre d etat' : 'barre de gestes',
      b.dataset.teinte || null, b.dataset.teinteSource || null]));
    const familles = [], ombresVues = [], ombresCadre = [], icones = [];

    // horsJetons : ce qui se peint sur l'element, compare aux jetons.
    const jugerJetons = (el, s, b, svg, texte) => {
      const ici = fond(el), dessous = ici.c ? ici.c : null;
      const parent = el.parentElement ? fond(el.parentElement) : { c: [255, 255, 255, 1] };
      const essai = (prop, val, sur) => {
        const c = couleur(val);
        if (c && c[3] > 0 && !jetonCouleur(c, sur)) horsJeton(el, prop, val);
      };
      if (texte && !svg) essai('couleur', s.color, dessous);
      essai('fond', s.backgroundColor, parent.c || null);
      ['Top', 'Right', 'Bottom', 'Left'].forEach(cote => {
        if (parseFloat(s['border' + cote + 'Width']) > 0 && !/none|hidden/.test(s['border' + cote + 'Style']))
          essai('bordure', s['border' + cote + 'Color'], parent.c || null);
      });
      if (svg && /^(path|rect|circle|ellipse|line|polyline|polygon|text|tspan)$/i.test(el.tagName)) {
        if (s.fill !== 'none') essai('remplissage', s.fill, dessous);
        if (s.stroke !== 'none' && parseFloat(s.strokeWidth) > 0) essai('trait', s.stroke, dessous);
      }
      if (/gradient\(/.test(s.backgroundImage))
        (s.backgroundImage.match(COULEURS_CSS) || []).forEach(v => essai('arret de degrade', v, parent.c || null));
      if (texte && jetons.polices.length && !jetons.polices.includes(premiere(s.fontFamily))) horsJeton(el, 'police', premiere(s.fontFamily));
      ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].forEach(coin => {
        const v = s['border' + coin + 'Radius'], n = parseFloat(v);
        if (!n) return;
        const capsule = /%/.test(v) ? n >= 50 : n >= Math.min(b.width, b.height) / 2 - 0.5;
        if (!capsule && (/%/.test(v) || !jetons.rayons.some(t => Math.abs(t - n) <= 0.5))) horsJeton(el, 'rayon', v);
      });
      couchesDe(s.boxShadow).forEach(k => { if (!jetons.ombres.has(k.replace(/\s+/g, ' '))) horsJeton(el, 'ombre', k); });
    };

    const ancetreListe = el => el.closest('li,tr,td,th,[role=list],[role=listitem],[role=row],[role=cell]');
    const tuile = el => {
      for (let e = el.parentElement; e && e !== ecran; e = e.parentElement) {
        const s = getComputedStyle(e), b = e.getBoundingClientRect(), c = couleur(s.backgroundColor);
        const habille = (c && c[3] > 0) || parseFloat(s.borderTopWidth) > 0 || s.boxShadow !== 'none';
        if (habille && parseFloat(s.borderTopLeftRadius) > 0 && b.width * b.height < E.width * E.height / 2) return e;
      }
      return null;
    };

    // finition : heuristiques declarees dans l'en-tete.
    const jugerFinition = (el, s, b, svg, texte, cible) => {
      const px = parseFloat(s.fontSize), t = texte ? textePropre(el) : '';
      if (texte && !svg) {
        const heros = el.closest('[data-heros]');
        if (/\d/.test(t) && (ancetreListe(el) || tuile(el)) && !/tabular-nums/.test(s.fontVariantNumeric))
          ff['F-A1'].push([nomDe(el) + (heros ? ' (heros)' : ''), s.fontVariantNumeric]);
        const n = lignes(el);
        const style = s.textWrapStyle || s.textWrap || '';
        if (px >= 20 && n > 1 && !/balance/.test(style)) ff['F-A2'].push([nomDe(el), n + ' lignes, text-wrap ' + (style || '?')]);
        const lettres = t.replace(/[^\p{L}]/gu, '');
        const capitales = s.textTransform === 'uppercase' || (lettres.length >= 2 && lettres === lettres.toUpperCase() && lettres !== lettres.toLowerCase());
        const ls = s.letterSpacing === 'normal' ? 0 : parseFloat(s.letterSpacing);
        if (capitales && ls <= 0) ff['F-A4'].push([nomDe(el), 'letter-spacing ' + s.letterSpacing]);
        const lh = s.lineHeight === 'normal' ? 1.2 : parseFloat(s.lineHeight) / px;
        if (px >= 40 && lh > 1.21) ff['F-A5'].push([nomDe(el), 'interligne ' + lh.toFixed(2) + ' a ' + px + ' px (1,2 au plus)']);
        else if (px < 20 && n > 1 && lh < 1.39) ff['F-A5'].push([nomDe(el), 'interligne ' + lh.toFixed(2) + ' a ' + px + ' px (1,4 au moins)']);
        if (+s.fontWeight < 400 && px < 20) ff['F-A6'].push([nomDe(el), 'graisse ' + s.fontWeight + ' a ' + px + ' px']);
        if (px < 11) ff['F-A9'].push([nomDe(el), px + ' px (11 au moins)']);
        else if (px < 12 && t.length > 24) ff['F-A9'].push([nomDe(el), px + ' px pour un texte lu (12 au moins)']);
        if (/\.\.\./.test(t)) ff['F-A10'].push([nomDe(el), '« ... » au lieu de « … »']);
        if (/["']/.test(t)) ff['F-A10'].push([nomDe(el), 'guillemet ou apostrophe droits']);
        if (ESPACE_UNITE.test(t)) ff['F-A10'].push([nomDe(el), 'espace ordinaire avant l unite : « ' + t.match(ESPACE_UNITE)[0] + ' »']);
        const fam = premiere(s.fontFamily);
        if (!familles.includes(fam)) familles.push(fam);
      }
      if (texte && REMPLISSAGE.test(t)) ff['F-F1'].push([nomDe(el), t.match(REMPLISSAGE)[0]]);
      if (el.matches('input,textarea')) {
        const v = (el.value || '') + ' ' + (el.placeholder || '');
        if (REMPLISSAGE.test(v)) ff['F-F1'].push([nomDe(el), v.match(REMPLISSAGE)[0]]);
      }
      if (el.closest('[data-asset]') || el.matches('img,canvas,video')) {
        if (el.matches('img') && el.naturalWidth && el.naturalHeight && s.objectFit === 'fill') {
          const ecart = Math.abs((b.width / b.height) / (el.naturalWidth / el.naturalHeight) - 1);
          if (ecart > 0.02) ff['F-F4'].push([nomDe(el), 'ratio affiche ' + (b.width / b.height).toFixed(3) + ', naturel '
            + (el.naturalWidth / el.naturalHeight).toFixed(3) + ', object-fit fill']);
        }
        if (!el.matches('img') || !/\.svg(\?|#|$)/i.test(el.getAttribute('src') || '')) return;
      }
      if (/gradient\(/.test(s.backgroundImage) && !/in ok(lch|lab)/.test(s.backgroundImage))
        ff['F-B6'].push([nomDe(el), s.backgroundImage.slice(0, 80)]);
      const R = parseFloat(s.borderTopLeftRadius);
      if (R > 0 && !svg) [...el.children].forEach(k => {
        const kb = k.getBoundingClientRect(), ks = getComputedStyle(k), m = kb.left - b.left, mt = kb.top - b.top;
        const Rk = parseFloat(ks.borderTopLeftRadius);
        if (m > 0 && m <= 24 && Math.abs(m - mt) <= 1 && Rk > 0) {
          const attendu = Math.max(0, R - m);
          if (Math.abs(Rk - attendu) > 1) ff['F-C1'].push([nomDe(k), 'rayon ' + Rk + ' px, attendu ' + attendu.toFixed(1) + ' (parent ' + R + ' px, marge ' + m.toFixed(1) + ' px)']);
        }
      });
      // Chrome calcule le coin rond par defaut en superellipse(1) ; sans rayon, corner-shape ne dessine rien.
      if (plateforme === 'android' && R > 0 && s.cornerShape && !/^(round|superellipse\(1\))$/.test(s.cornerShape))
        ff['F-C3'].push([nomDe(el), 'corner-shape ' + s.cornerShape]);
      const cs = couchesDe(s.boxShadow).map(couche).filter(k => !k.inset);
      if (cs.length) {
        const bord = couleur(s.borderTopColor);
        if (parseFloat(s.borderTopWidth) >= 1 && s.borderTopStyle !== 'none' && bord && bord[3] >= 0.9
            && cs.some(k => k.c && k.c[3] >= 0.15 && k.flou >= 8)) ff['F-C4'].push([nomDe(el), 'bordure ' + s.borderTopColor + ' et ombre forte']);
        if (cs.length === 1) ff['F-D1'].push([nomDe(el), 'une seule couche']);
        cs.filter(k => k.c && k.c[3] > 0.25).forEach(k => ff['F-D1'].push([nomDe(el), 'couche d opacite ' + k.c[3].toFixed(2)]));
        if (colore) cs.filter(k => k.c && k.c.slice(0, 3).every(v => v <= 2)).forEach(() => ff['F-D3'].push([nomDe(el), 'ombre noire pure sur fond ' + (r.fond.hex || 'colore')]));
        ombresCadre.push([el, cs]);
        if (!ombresVues.includes(s.boxShadow)) { ombresVues.push(s.boxShadow); if (ombresVues.length > 5) ff['F-D5'].push([nomDe(el), s.boxShadow.slice(0, 80)]); }
      }
      if (el.matches('svg') && !el.ownerSVGElement || (el.matches('img') && /\.svg(\?|#|$)/i.test(el.getAttribute('src') || ''))) icones.push([el, b, s]);
    };
    // Ancetre entre l'element et le cadre qui coupe ou fait defiler cet axe.
    const ancetreQuiCoupe = (el, axe) => {
      for (let e = el.parentElement; e && e !== ecran; e = e.parentElement)
        if (getComputedStyle(e)['overflow' + axe] !== 'visible') return e;
      return null;
    };
    // Exclus des chevauchements : tourne, transforme ou decoratif (aria-hidden), le cadre non compris.
    const libre = el => {
      for (let e = el; e && e !== ecran; e = e.parentElement) {
        const s = getComputedStyle(e);
        if (s.transform !== 'none' || (s.rotate && s.rotate !== 'none') || e.getAttribute('aria-hidden') === 'true') return false;
      }
      return true;
    };

    const textes = [], actifs = [], coupeurs = [];
    ecran.querySelectorAll('*').forEach(el => {
      const s = getComputedStyle(el), b = el.getBoundingClientRect();
      if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0 || !b.width || !b.height) return;
      const svg = el instanceof SVGElement;
      const texte = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
      const lienEnLigne = el.matches('a') && s.display === 'inline';
      const pointeur = s.cursor === 'pointer' && el.parentElement && getComputedStyle(el.parentElement).cursor !== 'pointer';
      const cible = !svg && !lienEnLigne && (el.matches(CIBLE) || pointeur);

      if (texte) {
        textes.push([el, b]);
        const px = parseFloat(s.fontSize), grand = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700), seuil = grand ? 3 : 4.5;
        const f = svg ? fondSvg(el) : fond(el);
        const brut = couleur(svg ? s.fill : s.color);
        const plein = s.webkitTextFillColor && couleur(s.webkitTextFillColor);
        if (f.cause) r.aEchantillonner.push([nomDe(el), f.cause, boite(b)]);
        else if (!brut) r.aEchantillonner.push([nomDe(el), 'remplissage SVG non uni', boite(b)]);
        else if (!svg && plein && plein[3] === 0) r.aEchantillonner.push([nomDe(el), 'texte en degrade', boite(b)]);
        else {
          const a = brut[3] * opacite(el, f.el) * (svg ? +s.fillOpacity : 1);
          const k = ratio(melange([brut[0], brut[1], brut[2], a], f.c), f.c);
          if (k < seuil) r.contraste.push([nomDe(el), +k.toFixed(2), seuil]);
        }
        const fam = s.fontFamily.split(',')[0].trim();
        const p = r.polices[fam] = r.polices[fam] || { tailles: [], graisses: [], nonRendues: [] };
        if (!p.tailles.includes(px)) p.tailles.push(px);
        if (!p.graisses.includes(s.fontWeight)) {
          p.graisses.push(s.fontWeight);
          if (!rendue(fam, s)) p.nonRendues.push(s.fontWeight + (s.fontStyle === 'normal' ? '' : ' ' + s.fontStyle));
        }
        const teinteTexte = svg ? s.fill : s.color;
        if (!r.couleursTexte.includes(teinteTexte)) r.couleursTexte.push(teinteTexte);
      }

      // Debordements : le texte coupe par son propre cadre, ou qui sort de sa boite sans etre coupe.
      const coupeX = /hidden|clip/.test(s.overflowX), coupeY = /hidden|clip/.test(s.overflowY);
      if (texte && !svg) {
        if (coupeX && el.scrollWidth > el.clientWidth + 1) r.deborde.push(nomDe(el) + (s.textOverflow === 'ellipsis' ? ' (tronque)' : ' (coupe en largeur)'));
        else if (coupeY && el.scrollHeight > el.clientHeight + 1) r.deborde.push(nomDe(el) + (s.webkitLineClamp !== 'none' ? ' (tronque en lignes)' : ' (coupe en hauteur)'));
        else if (s.display !== 'inline' && s.overflowX === 'visible' && el.scrollWidth > el.clientWidth + 1) r.deborde.push(nomDe(el) + ' (sort de sa boite)');
      }
      if ((coupeX || coupeY) && !svg) coupeurs.push([el, b, coupeX, coupeY]);

      // Contraste hors texte (WCAG 1.4.11) : contour d'un champ, icone d'un bouton sans texte.
      if (el.matches(CHAMP)) {
        const dehors = fond(el.parentElement), dedans = fond(el);
        if (!dehors.cause && !dedans.cause) {
          let k = ratio(dedans.c, dehors.c);
          ['Top', 'Right', 'Bottom', 'Left'].forEach(cote => {
            const c = couleur(s['border' + cote + 'Color']);
            if (parseFloat(s['border' + cote + 'Width']) >= 1 && s['border' + cote + 'Style'] !== 'none' && c && c[3] > 0)
              k = Math.max(k, ratio(melange(c, dehors.c), dehors.c));
          });
          if (k < 3) r.contrasteNonTexte.push([nomDe(el), +k.toFixed(2), 3, 'contour de champ']);
        }
      } else if (cible && !el.textContent.trim()) {
        const trace = [...el.querySelectorAll('svg *')].find(t => {
          const ts = getComputedStyle(t), c = couleur(ts.stroke), p = couleur(ts.fill);
          return (c && c[3] > 0 && parseFloat(ts.strokeWidth) > 0) || (p && p[3] > 0 && !/^(svg|g|defs)$/i.test(t.tagName));
        });
        if (trace) {
          const ts = getComputedStyle(trace), c = couleur(ts.stroke), p = couleur(ts.fill);
          const teinte = c && c[3] > 0 && parseFloat(ts.strokeWidth) > 0 ? c : p, f = fond(el);
          if (!f.cause) {
            const k = ratio(melange(teinte, f.c), f.c);
            if (k < 3) r.contrasteNonTexte.push([nomDe(el), +k.toFixed(2), 3, 'icone']);
          }
        }
      }

      if (cible) {
        if (b.width < 24 || b.height < 24) r.ciblesSous24.push([nomDe(el), Math.round(b.width), Math.round(b.height)]);
        else if (b.width < 44 || b.height < 44) r.ciblesSous44.push([nomDe(el), Math.round(b.width), Math.round(b.height)]);
        if (r.ciblesSous48 && (b.width < 48 || b.height < 48)) r.ciblesSous48.push([nomDe(el), Math.round(b.width), Math.round(b.height)]);
      }

      // ---------- 3.0 ----------
      const dansBarre = el.closest(BARRES);
      // Zones systeme : une cible ou un texte de contenu sous une barre du gabarit.
      if (!dansBarre && (cible || (texte && !el.closest('[aria-hidden="true"]'))))
        barres.forEach(([barre, B]) => {
          const dx = Math.min(b.right, B.right) - Math.max(b.left, B.left), dy = Math.min(b.bottom, B.bottom) - Math.max(b.top, B.top);
          if (dx > 0.5 && dy > 0.5) r.zonesSysteme.push([nomDe(el), barre.hasAttribute('data-barre-etat') ? 'barre d etat' : 'barre de gestes', Math.round(dy)]);
        });
      if (!dansBarre && !el.closest(HORS_JETONS)) jugerJetons(el, s, b, svg, texte);
      if (!dansBarre) jugerFinition(el, s, b, svg, texte, cible);
      if ((texte || cible) && libre(el)) actifs.push([el, b]);

      // Position dans le cadre : hors cadre en largeur ou au-dessus = defaut ; sous le pli = information.
      if (texte || cible) {
        if (!ancetreQuiCoupe(el, 'X') && (b.left < E.left - 1 || b.right > E.right + 1)) r.horsCadre.push(nomDe(el));
        else if (!ancetreQuiCoupe(el, 'Y')) {
          if (b.top < E.top - 1) r.horsCadre.push(nomDe(el));
          else if (b.top >= E.bottom - 1) r.sousLePli.elements++;
          else if (b.bottom > E.bottom + 1) r.sousLePli.coupesParLeBas.push(nomDe(el));
        }
      }
    });

    // Un conteneur qui coupe n'est signale que s'il coupe du texte (une image recadree ne compte pas).
    coupeurs.forEach(([el, C, coupeX, coupeY]) => {
      const coupe = textes.find(([t, T]) => t !== el && el.contains(t) &&
        ((coupeX && (T.left < C.left - 1 || T.right > C.right + 1)) || (coupeY && (T.top < C.top - 1 || T.bottom > C.bottom + 1))));
      if (coupe) r.deborde.push(nomDe(el) + ' (coupe ' + nomDe(coupe[0]) + ')');
    });

    for (let i = 0; i < actifs.length; i++) for (let j = i + 1; j < actifs.length; j++) {
      const [a, A] = actifs[i], [c, C] = actifs[j];
      if (a.contains(c) || c.contains(a)) continue;
      const dx = Math.min(A.right, C.right) - Math.max(A.left, C.left), dy = Math.min(A.bottom, C.bottom) - Math.max(A.top, C.top);
      if (dx > 1 && dy > 1) r.chevauche.push([nomDe(a), nomDe(c)]);
    }

    // ---------- 3.0 : ce qui se juge sur l'ensemble du cadre ----------
    familles.slice(2).forEach(f => ff['F-A8'].push([f, 'troisieme famille ou suivante (' + familles.join(', ') + ')']));

    // F-D2 : une seule source de lumiere. Direction de la couche la plus floue de chaque ombre.
    const dirs = ombresCadre.map(([el, cs]) => {
      const k = cs.reduce((p, q) => (q.flou > p.flou ? q : p));
      return { el, k, a: (k.x || k.y) ? Math.atan2(k.y, k.x) * 180 / Math.PI : null };
    });
    const angles = dirs.filter(d => d.a !== null).map(d => Math.round(d.a / 15) * 15);
    if (angles.length > 1) {
      const compte = {}; angles.forEach(a => (compte[a] = (compte[a] || 0) + 1));
      const maj = +Object.keys(compte).sort((p, q) => compte[q] - compte[p])[0];
      dirs.filter(d => d.a !== null && Math.abs(((d.a - maj + 540) % 360) - 180) > 30)
        .forEach(d => ff['F-D2'].push([nomDe(d.el), 'direction ' + d.a.toFixed(0) + ' deg, majoritaire ' + maj + ' deg']));
    }
    const parFlou = dirs.filter(d => d.k.c).sort((p, q) => p.k.flou - q.k.flou);
    for (let i = 1; i < parFlou.length; i++) {
      const bas = parFlou[i - 1], haut = parFlou[i];
      if (haut.k.flou > bas.k.flou && haut.k.c[3] > bas.k.c[3] + 0.01)
        ff['F-D2'].push([nomDe(haut.el), 'flou ' + haut.k.flou + ' px a opacite ' + haut.k.c[3].toFixed(2) + ', plus dense que flou '
          + bas.k.flou + ' px a ' + bas.k.c[3].toFixed(2)]);
    }

    // F-E3 : un jeu d'icones, un trait, des tailles 16, 20, 24 (28 a 40 dans un bouton sur android).
    const jeux = new Set(), traits = [];
    icones.forEach(([el, b]) => {
      const source = (el.getAttribute('src') || '') + ' ' + (el.getAttribute('class') || '');
      ICONES.forEach(([nom, re]) => re.test(source) && jeux.add(nom));
      const cote = Math.round(Math.max(b.width, b.height));
      const bouton = plateforme === 'android' && el.closest('button,[role=button]');
      if (![16, 20, 24].includes(cote) && !(bouton && cote >= 28 && cote <= 40)) ff['F-E3'].push([nomDe(el), 'taille ' + cote + ' px']);
      if (el.matches('svg')) {
        const vb = el.viewBox && el.viewBox.baseVal, trace = [...el.querySelectorAll('*')].find(t => getComputedStyle(t).stroke !== 'none');
        if (trace && vb && vb.width) traits.push([el, parseFloat(getComputedStyle(trace).strokeWidth) * b.width / vb.width]);
      }
    });
    if (jeux.size > 1) ff['F-E3'].push(['(cadre)', 'jeux d icones mêlés : ' + [...jeux].join(', ')]);
    if (traits.length > 1) {
      const t0 = traits[0][1];
      traits.filter(([, t]) => Math.abs(t - t0) > 0.25).forEach(([el, t]) => ff['F-E3'].push([nomDe(el), 'trait ' + t.toFixed(2) + ' px, premier ' + t0.toFixed(2) + ' px']));
    }

    // Heros de l'ecran-vitrine.
    if (ecran.hasAttribute('data-vitrine')) {
      const h = ecran.querySelector('[data-heros]');
      if (!h) r.heros = { erreur: 'cadre data-vitrine sans element data-heros' };
      else {
        const H = h.getBoundingClientRect();
        const tailles = [h, ...h.querySelectorAll('*')].filter(e => textePropre(e)).map(e => parseFloat(getComputedStyle(e).fontSize));
        const visible = Math.max(0, Math.min(H.bottom, E.bottom) - Math.max(H.top, E.top));
        r.heros = { element: nomDe(h), seuil: 2.5 };
        if (tailles.length) {
          const t = Math.max(...tailles);
          if (isNaN(corpsPx)) r.heros.erreur = '--taille-corps absente : ratio du heros texte non calcule';
          else Object.assign(r.heros, { taille: t, corps: corpsPx, ratio: +(t / corpsPx).toFixed(2), ok: t / corpsPx >= 2.5 });
        }
        const image = h.matches('img,svg,canvas,picture,video,[data-asset]') || h.querySelector('img,svg,canvas,picture,video,[data-asset]')
          || getComputedStyle(h).backgroundImage !== 'none';
        if (image) r.heros.partDuCadre = { part: +(visible / E.height).toFixed(3), hauteur: Math.round(visible), seuil: 'a caler sur l essai' };
      }
    }
    out.push(r);
  });
  // Sans ecran-vitrine, le heros n'est pas mesure : le dire sur le premier cadre plutot que rendre null partout.
  if (out.length && !document.querySelector('[data-ecran][data-vitrine]'))
    out[0].heros = { erreur: 'aucun cadre data-vitrine : heros non mesure' };
  const pre = document.createElement('pre');
  pre.id = 'mesures';
  pre.hidden = true;
  pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
});
