# Modèle d'image et Blender : capacités, coûts, limites, licences

> Décision de l'utilisateur du 02.12.2026 : le rendu 3D de la **forme** de sa maison peut être envoyé à Gemini comme image de référence. Forme seule : aucune adresse, aucun nom, aucune mesure en texte, ni dans le prompt ni dans l'image.

Extrait de `docs/chantiers/graphiste-v3/B-outils-production.md`, de ses essais (`essais/`) et de `PROPOSITION-3.0.md` § 6.4 et 6.5. Pages lues le 02.12.2026. Niveaux : **[officiel]** page de l'éditeur ; **[praticien]** ; **[isolé]** témoignage unique ; **[essai]** mesuré dans le conteneur (4 vCPU Xeon 2,1 GHz, 15 Go, sans GPU). Options exactes de `image.py` et `studio-blender.py` : l'aide de l'outil (`--help`).

### Modèles Gemini

Identifiants relevés le 02.12.2026, à revérifier avant usage [officiel, https://aistudio.google.com/docs/image-generation.md.txt] :

| Nom | Identifiant | Prix 1K |
|---|---|---|
| Nano Banana 2.1 (« Recommended for all new projects ») | `gemini-nano-banana-2.1` | 0,0336 $ (lot : 0,0168 $) |
| Nano Banana 2 | `gemini-3.1-flash-image` | 0,067 $ |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | 0,0336 $ |
| Nano Banana Pro | `gemini-3-pro-image` | 0,134 $ (1K-2K) |
| 2.5 Flash Image, arrêt annoncé au 15.03.2027 | `gemini-2.5-flash-image` | 0,039 $ |

`image.py` n'admet que les quatre premiers (table `MODELES` du script, défaut `gemini-nano-banana-2.1`) : le dernier est déprécié. Appel par l'API Interactions (`POST /v1beta/interactions`, en-tête `Api-Revision: 2026-05-20`, `store: false` pour que la requête ne soit pas conservée) ; sources en tête du script.

Prix : https://aistudio.google.com/docs/pricing [officiel], sans date de mise à jour visible. **Pas de niveau gratuit.** Un modèle absent de cette table est « à vérifier ».

### Références admises

Jusqu'à 14 images par requête. 2.1 et 2 : 10 objets et 4 personnages. Pro : 6 objets, 5 personnages, **3 références de style**. Lite : « Not optimized for multiple reference inputs ». [officiel]

Une référence vient de `refs\` de la variante : rendu de l'atelier ou ressource CC0. Jamais une photo, une capture ou un plan de l'utilisateur, sauf son accord écrit dans le brief, ou la forme de sa maison (décision en tête).

### Tailles, réflexion, SynthID, transparence

- Sorties 1K, 2K, 4K ; 512 px en plus sur NB 2. [officiel]
- **SynthID** sur toutes les images. [officiel]
- Réflexion (« thinking ») activée par défaut sur Gemini 3, non désactivable, **facturée**. [officiel]
- **Transparence : non documentée.** Pour un objet isolé : fond uni, puis `image.py detourer`.

### Coût par planche

3 variantes × (6 tirages de héros + 2 images × 4) ≈ 42 images : ≈ 1,40 $ en 2.1, ≈ 5,60 $ en Pro. Deux à trois fois plus avec les reprises. Réflexion en plus, non chiffrée. (Proposition § 6.4.)

### Confidentialité et propriété

Services payants : « Google doesn't use your prompts or responses to improve our products ». Pour l'EEE, la Suisse et le Royaume-Uni, ces conditions s'appliquent à tous les services, quota gratuit compris. Google « won't claim ownership » sur le contenu généré. Conditions en vigueur au 23.03.2026. [officiel, https://aistudio.google.com/docs/terms]

### Cohérence en série

Un praticien : « Nano Banana 2 is great for one image, but totally fails to sequence renderings ». Forum McNeel, 18-19.06.2026 [isolé] : https://discourse.mcneel.com/t/ai-to-show-rendered-product-in-different-contexts/219926?page=2. Parade : figer une référence de style et la repasser à chaque appel ; ne demander que 2 ou 3 variantes.

### Blender : version et installation

- `bpy` 5.3.0, licence GPL-3.0. Python **==3.13.\*** exactement. Roues Windows x86-64 et ARM64, Linux glibc 2.28+ x86-64, macOS 13+ ARM64. [officiel, https://pypi.org/project/bpy/]
- Dates incohérentes sur PyPI : 5.3.0 « Latest release » au 10.11.2026, 5.2.5 au 24.11.2026. Épingler après relecture.
- Essai : `uv venv -p python3.13` puis `uv pip install bpy==5.3.0` : 10 s, 1003 Mo, import 1,4 s, version `5.3.0`. [essai]
- Poste Windows : roue présente, **non essayé**.

### Blender : temps mesurés

Cycles CPU, débruitage, 800 × 800 px [essai] :

| Scène | Échantillons | Rendu |
|---|---|---|
| Maison argile, soleil et ciel physique, caméra orthographique | 64 | 26,3 s |
| Idem, ciel `MULTIPLE_SCATTERING` | 32 | 14,4 s |
| HDRI CC0, argile procédurale (bosselage, AO, sous-surface), 85 mm, profondeur de champ | 48 | 81,6 s |

L'AO et la sous-surface multiplient le temps par 5 environ. Héros pleine hauteur et poste Windows : non mesurés.

### Blender : ciels et looks

- Sky Texture : `SINGLE_SCATTERING`, `MULTIPLE_SCATTERING`, `PREETHAM`, `HOSEK_WILKIE`. `NISHITA` est **refusé** en 5.3. [essai]
- Gestion des couleurs AgX ; les looks s'écrivent `"AgX - Medium High Contrast"`, etc. [essai]

### Blender : EEVEE indisponible

EEVEE échoue sans GPU dans le conteneur (`Unable to initialize a Vulkan 1.1 instance`, `Couldn't open libEGL.so.1`, code 134). Cycles CPU seulement. EEVEE avec le GPU du poste : non testé. [essai ; tickets https://projects.blender.org/blender/blender/issues/54638 , https://projects.blender.org/blender/blender/issues/85336]

### Blender : ce que le moteur ne fait pas

Il donne la lumière : illumination globale, ombres douces, occlusion. Il ne fait ni le dessin ni l'usure. Avec des primitives, le rendu reste « jouet propre ». À 800 px, le bosselage disparaît sous le débruiteur. L'usure se construit : modèles et textures CC0, biseaux sur toutes les arêtes. (Essai `clay_v2_hdri.png`.)

### Blender : formats admis

Seuls des formats sans code entrent : glTF/GLB, OBJ, HDR/EXR, PNG/JPG. **Jamais un `.blend` d'un tiers**, qui peut porter des scripts. Ressources CC0 dans un dossier à elles, jamais exécutées. (Proposition § 6.5.)

### Sources CC0

- **Poly Haven** : HDRI, textures, modèles, CC0, sans attribution. `https://api.polyhaven.com/files/<id>` rend l'URL de téléchargement, sans compte. https://polyhaven.com/license [officiel + essai]
- **ambientCG** : matériaux, textures, HDRI, CC0 1.0. https://docs.ambientcg.com/license/ [officiel]
- **Kenney** : assets CC0, usage commercial libre. https://kenney.nl/support [officiel]

### Polices et icônes : licences

- **Material Symbols** : Apache 2.0. Axes FILL 0-1, wght 100-700, GRAD, opsz 20-48. `@material-symbols/svg-400` 0.49.0 (12.11.2026). Jeu natif d'Android. https://developers.google.com/fonts/docs/material_symbols [officiel]
- **Phosphor** : MIT, 1 248 icônes, six graisses dont Duotone. `@phosphor-icons/core` 2.1.1. https://github.com/phosphor-icons/homepage [officiel]
- **Fontsource** : fontes libres en paquets npm, licence propre à chaque fonte, à lire. https://fontsource.org/docs/getting-started/introduction [officiel]
- **unDraw** : usage commercial sans attribution, mais moissonnage automatisé, redistribution en pack et entraînement d'IA **interdits**. https://undraw.co/license [officiel]

### Écarté, et pourquoi

- **three-gpu-pathtracer** : bascule vers WebGPU seul, demande three 0.187+, n'apporte rien de plus que Cycles.
- **EEVEE en conteneur** : échec libEGL.
- **Imagen** : `imagen-4.0-generate-001` arrêté au 17.08.2026, modèles dépréciés.
- **potrace** : noir et blanc seulement, 2019.
- **vtracer sur un héros** : posterise, perd les dégradés, donne les « formes vectorisées » rejetées. Icônes et spots à aplats seulement.
- **Lottie, Rive** : rien pour une planche fixe.
- **Téléchargement automatisé d'unDraw** : interdit par sa licence.
- **Script `bpy` généré à la volée** pour échapper à l'invariant I13 : contournement d'une garde.

### Schéma de scene.json

Proposition § 6.5. `|` sépare les formes admises.

```
camera   {type: perspective | orthographique, focale_mm, position[3], cible[3], decalage[2]}
lumiere  {hdri: chemin, rotation_deg, force}
         | {soleil: elevation_deg, azimut_deg, taille_deg, temperature_k}
objets   [{source: chemin.glb | primitive {type, cotes, biseau_mm},
           position, rotation, echelle,
           materiau {couleur_hex, rugosite,
                     textures {couleur, rugosite, normale},
                     usure {salissure, bosselage}}}]
sol      {attrape_ombre: true}
fond     transparent | couleur_hex | hdri
rendu    {echantillons, debruitage, look, largeur, hauteur,
          profondeur_de_champ {distance, ouverture}}
```

`fond: transparent` sert à poser l'image sous le HTML. `rendre` écrit aussi `<png>.info.json` : positions à l'écran de l'objet, de son pied et de l'horizon.

### Non vérifié

Forme de l'API Gemini ; transparence Gemini ; Blender sous Windows ; héros pleine hauteur ; trois rendus Cycles en parallèle sur 4 vCPU ; page de manuel du Sky Texture (403 : les types de ciel viennent de l'essai).
