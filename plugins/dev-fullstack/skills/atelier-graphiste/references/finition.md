# Finition d'un écran

> Version 1.0 — 02.12.2026 (tirée de la recherche du 02.12.2026, gardée avec `graphiste` 2.7). Sources, niveaux et pages lues de chaque ligne : `docs/chantiers/graphiste-v3/C-finition.md` du dépôt `claude-profiles`, § 1. Une ligne cède devant la fiche de direction quand la fiche le dit.

## Mesuré par `mesures.js` (champ `finition`, par code)

Ce qui sort se corrige, ou s'écrit dans la note avec son motif.

| Code | Règle | Ce que le script signale |
|---|---|---|
| F-A1 | Chiffres qui se comparent ou changent (montants, heures, compteurs, listes) en `font-variant-numeric: tabular-nums` | élément à chiffres dans une liste ou une tuile sans `tabular-nums` (le chiffre d'affiche du héros peut s'en passer : le dire) |
| F-A2 | Titres en `text-wrap: balance`, textes courts en `pretty` | titre de 20 px ou plus sur plusieurs lignes sans `balance` |
| F-A4 | Capitales toujours espacées | texte en capitales à interlettrage nul ou négatif |
| F-A5 | Interligne dégressif : 1,2 au plus dès 40 px, 1,4 au moins pour le corps | ratio hors de ces bornes |
| F-A6 | Aucune graisse sous 400 en dessous de 20 px | graisse fine en petit |
| F-A8 | Deux familles au plus, icônes à part | troisième famille rendue |
| F-A9 | Rien sous 11 px ; 12 px pour un contenu qu'on lit | taille minimale franchie |
| F-A10 | `…` et non `...` ; guillemets typographiques ; espace insécable entre un nombre et son unité | motif trouvé dans un texte visible |
| F-B6 | Dégradés interpolés `in oklch` ou `in oklab` | dégradé d'interface en sRGB |
| F-C1 | Rayons concentriques : rayon intérieur = rayon extérieur − marge, quand la marge fait 24 px ou moins | écart de plus de 1 px |
| F-C3 | Sur Android, coins en arc de cercle, pas de `corner-shape` | `corner-shape` présent |
| F-C4 | La bordure fait la structure, l'ombre l'élévation | surface à bordure opaque et ombre forte à la fois |
| F-D1 | Ombres en deux couches au moins, aucune couche seule au-delà de 0,25 d'opacité | ombre à une couche, ou trop dense |
| F-D2 | Une seule source de lumière : même direction partout ; plus une surface monte, plus le flou grandit et l'opacité baisse | directions ou progressions incohérentes |
| F-D3 | Ombres teintées du fond quand le fond n'est pas neutre | ombre noire pure sur fond coloré |
| F-D5 | Cinq ombres distinctes au plus | sixième valeur |
| F-E3 | Un seul jeu d'icônes, un seul trait par écran, tailles 16, 20 ou 24 (28 à 40 pour un bouton M3) | traits ou tailles mêlés |
| F-F1 | Aucun texte de remplissage | « lorem », « item 1 », « test », « xxx » |
| F-F4 | Images non déformées | ratio affiché éloigné du ratio naturel sans `object-fit: cover` |

Avec eux : `horsJetons` (couleurs, polices, rayons et ombres pris aux seuls jetons), `heros` (2,5 fois le corps sur l'écran-vitrine), `zonesSysteme` (rien d'interactif ni de contenu clé sous la barre d'état ni sous la barre de gestes), `polices.nonRendues` vide.

## À l'œil, sur découpe agrandie

- **Raccord image et interface** : l'ombre et la lumière des surfaces suivent celles de l'image ; le texte tient sur la zone calme ; aucun halo ni bord dur au détourage.
- **Ombre d'un objet 3D** : bord doux à 200 % ; une ombre dure est un interdit absolu.
- **Correction optique** de 1 à 2 px quand la perception bat la géométrie : côté icône d'un bouton un peu moins rembourré que le côté texte, triangle « lecture » décalé vers la droite.
- **Une famille de formes par rôle** ; un symbole et un texte ne se groupent pas dans un conteneur qu'on lirait comme un seul bouton.
- **Neutres teintés** vers la teinte de la fiche ; pas de texte gris sur un fond coloré : sa teinte est celle du fond.
- **Dégradés sans bandes** : sur un grand aplat sombre, un grain léger plutôt que des arrêts ; ni fondu au noir par `mask`, ni rectangle flouté (un `radial-gradient` à la place).
- **Accent rare** : un à trois éléments, un seul de grande surface.
- **Filet d'image** : 1 px à 10 % d'opacité, noir en clair, blanc en sombre, `outline-offset: -1px`, sur une image dans une carte (pas à fond perdu).
- **Filets fins** nets au facteur de rendu, sans bavure sur deux pixels.
- **En thème sombre**, l'élévation passe par une surface plus claire et un anneau clair, pas par une ombre noire.
- **Alignement** : les bords gauches tombent sur trois valeurs au plus ; les écarts verticaux sont des multiples de 4.
- **Icône pleine pour l'état actif seulement** (onglet sélectionné, favori).
- **États** : au moins un état non nominal par parcours (vide qui invite à créer, erreur à côté de sa cause, sélection).
- **Barre d'état propre** (heure fixe, réseau et batterie pleins, aucune notification) et **bord à bord** sur Android : l'en-tête ou l'image passe sous la barre d'état transparente ; la barre de gestes n'a pas de fond. Le gabarit le fait ; ne pas le défaire.
- **Mouvement annoncé** (s'il y en a un dans la fiche) : interaction sous 300 ms, sortie douce, jamais depuis `scale(0)`, pression à 0,96, ressort M3 nommé sur Android, repli en fondu sous mouvement réduit.
