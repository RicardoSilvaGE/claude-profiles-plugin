# Android : barres système et Material 3 Expressive

> Décision de l'utilisateur du 02.12.2026 : les apps Android prennent les icônes **Material Symbols**.

Extrait de `docs/chantiers/graphiste-v3/C-finition.md` (§ 1 G, § 2, § 5). Niveaux : **N** norme ou code source (androidx, AOSP) ; **O** guide officiel d'un éditeur ; **P** praticien reconnu ; **T** témoignage ou résumé tiers. Les sources, avec leur URL, sont en fin de fichier.

### Barres système

- **Bord à bord** : depuis Android 15 (targetSdk 35), la barre d'état est transparente par défaut. L'en-tête ou l'image passe dessous. Jamais de barre d'état opaque d'une autre couleur. [O, Android system bars]
- **Barre d'état** : 24 dp par défaut ; le système prend `max(hauteur de l'encoche, 24 dp + bord incurvé)`. Téléphone à poinçon : plus haute, 32 à 52 dp selon l'appareil (ordre de grandeur non mesuré). [N, AOSP]
- **Barre de gestes** : 24 dp réservés (zone de geste 32 dp), poignée seule, fond transparent ; la poignée passe au clair ou au foncé selon le fond, contraste ≥ 3:1. Trois boutons : 48 dp, voile translucide. Maquetter les gestes, mode recommandé. [N + O]
- **Hauteurs M3** : barre d'app supérieure 64 dp (recherche intégrée 56) ; barre de navigation classique 80 dp ; barre courte Expressive (`ShortNavigationBar`) 64 dp, 3 à 5 destinations ; icône de navigation 24 dp ; indicateur actif en pilule. FAB 56 dp (coin 16), moyen 80 (coin 20), grand 96 (coin 28). Barre d'outils flottante 64 dp, capsule, élévation 3. [N, androidx]
- **Gabarit** : 412 × 915 ou 360 × 800 CSS px, échelle 2,625 ou 3 (largeurs d'usage, non sourcées : T). Capture Play : rapport long/court ≤ 2,3, côté ≥ 1080 px. [O, Play Console]

### Material 3 Expressive : ce que c'est

Une évolution de M3, pas un « Material 4 ». Annoncée le 13.05.2025, sur Pixel 6 et ultérieurs avec Android 16 QPR1 dès le 04.09.2025. Compose Material3 1.5.0 stable le 18.11.2026 (lu dans un résumé, à recouper). [O]

Google dit avoir mesuré (46 études, plus de 18 000 participants) : préférence pour l'expressif dans tous les âges, jusqu'à 87 % chez les 18–24 ans ; éléments clés repérés jusqu'à 4× plus vite. Limites publiées par Google : quitter une liste verticale familière, ou retirer les libellés d'actions, a dégradé l'utilisabilité ; une « forte minorité » préfère le calme. Recherche d'éditeur, non publiée en revue. [O]

### Taille des boutons

Le bouton clé est plus grand. XS 32 dp (icône 20), S 40 (20), M 56 (24, Title Medium), L 96 (32, Headline Small), XL 136 (40, Headline Large). Contours 1, 1, 1, 2 et 3 dp. [N]

### Formes qui changent avec l'état

Bouton rond (capsule) ou carré. Au repos, le carré prend le coin Medium (S), Large (M) ou Extra Large (L, XL) ; pressé, le coin se resserre ; sélectionné, le rond devient carré et inversement. Sur planche fixe, un bouton sélectionné à la forme inverse est un signe Expressive visible. [N]

### MaterialShapes, module de rupture

35 formes (Arch, Arrow, Boom, Bun, Burst, Circle, Clover4Leaf, Cookie4Sided, Diamond, Flower, Gem, Heart, Pill, Puffy, Sunny…). Masque d'avatar ou de vignette, indicateur de chargement, badge. **Un ou deux par écran**, pas partout. Expérimental côté Compose (à recouper). [N]

### Échelle de coins

0, 4, 8, 12, 16, **20**, 28, **32**, **48** dp, plus `full`. Les valeurs en gras sont les ajouts expressifs. [N, `ShapeTokens.kt`]

### Typographie Emphasized

Chaque style a un jumeau *Emphasized* : même taille, même interligne, graisse supérieure. La hiérarchie vient de la graisse à taille égale. Échelle : Display 57/64, 45/52, 36/44 ; Headline 32/40, 28/36, 24/32 ; Title 22/28, 16/24, 14/20 ; Body 16/24, 14/20, 12/16 ; Label 14/20, 12/16, 11/16. [N]

### Couleur dynamique

La palette vient du fond d'écran (Android 12+), rôles en tons HCT. Le contraste tient avec les paires `on-X`/`X`. Montrer le thème sur deux sources de couleur (marque, fond d'écran plausible). [O]

### Ressorts

Ressorts plutôt que courbes : expressif pour la vedette, standard pour l'utilitaire. Expressif (raideur / amortissement) : spatial 800/0,6, 380/0,8, 200/0,8 ; effets 3800/1, 1600/1, 800/1. Standard : spatial 1400/0,9, 700/0,9, 300/0,9. Sur planche fixe, le nommer en légende. [N, `ExpressiveMotionTokens.kt`]

### Profondeur

Le flou d'arrière-plan vit dans le système (notifications, réglages rapides, apps récentes), pas dans les apps. [O]

### Liquid Glass : non

Matériau d'Apple (iOS 26, WWDC25), réservé à la couche de navigation. Pas un langage Android : M3 Expressive passe par la couleur, la taille, la forme et le ressort. Une app Android en « verre liquide » se lit comme un portage iOS. [O]

### Idées Apple qui se transposent

- **Concentricité** : rayon intérieur = rayon parent − marge, jusqu'à 24 px de marge. [P + O]
- **Hiérarchie par la disposition et le regroupement**, pas par la décoration ; un seul effet de bord de défilement par vue. [O]

### Icônes Material Symbols

Contour par défaut, plein pour l'état actif par l'axe `FILL` ; grade −50 pour une icône claire sur fond sombre. Axe `opsz` 20–48, défaut 24. [O, README]

### Non vérifié

m3.material.io illisible par l'outil : jetons tirés du code androidx, pas du texte de doctrine. Cible de 48 dp non relue. Hauteur réelle de la barre d'état par appareil. Largeurs 360 et 412.

### Sources (lues le 02.12.2026)

- androidx Material3 (`androidx-main`, `VERSION: 41.1.19`) [N] : https://github.com/androidx/androidx/tree/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3
- AOSP `frameworks/base`, miroir [N] : https://github.com/aosp-mirror/platform_frameworks_base
- Android system bars [O] : https://developer.android.com/design/ui/mobile/guides/foundations/system-bars
- Compose Material3 releases [O] : https://developer.android.com/jetpack/androidx/releases/compose-material3
- Google Design, Expressive design (non daté) [O] : https://design.google/library/expressive-material-design-google-research
- Google, annonce du 13.05.2025 [O] : https://blog.google/products/android/material-3-expressive-android-wearos-launch/
- Play Console, preview assets [O] : https://support.google.com/googleplay/android-developer/answer/9866151
- Material Symbols README [O] : https://github.com/google/material-design-icons
- Apple WWDC25, 219 et 356 [O] : https://developer.apple.com/videos/play/wwdc2025/219/ , https://developer.apple.com/videos/play/wwdc2025/356/
- Krehel, `make-interfaces-feel-better` [P] : https://github.com/jakubkrehel/make-interfaces-feel-better
