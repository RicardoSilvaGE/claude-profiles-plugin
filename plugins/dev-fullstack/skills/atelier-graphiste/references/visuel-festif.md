# Visuel d'occasion — Mode D de `graphiste`

> Version 1.0 — 13.12.2026 (création avec `graphiste` 2.8, après deux refus d'une invitation d'anniversaire d'enfant jugée « pas très funky »). Lu en entier en Phase 0 du Mode D.

**Pourquoi un mode à part.** Un écran d'app se regarde chaque jour pour faire une tâche : la retenue y sert. Une affiche, une invitation ou une carte se regarde une fois. Elle doit faire envie à un public précis, puis donner trois informations. Les règles de retenue de la fiche (une seule source de variété, un seul élément signature, un ornement retiré, de l'air, silhouette typique, pas de scène à contempler) viennent d'études sur des sites web et des produits. Sur des images, l'effet s'inverse en partie : sur des peintures, des éléments plus nombreux et plus divers vont avec plus de beauté, et seul le désordre la fait baisser [appui N2 transposé — Marin et al. 2016, dossier 1, entrée « Ne pas réduire "beau" à "dépouillé" »]. En Mode D, ces règles de retenue cèdent donc à celles qui suivent. Restent dus : le plancher classique (aligné, net, ordonné), une palette en rampe, un langage de formes par variante, le contraste du texte d'informations, aucune donnée ajoutée, aucune apparence reprise.

**Niveau.** Sauf mention, ce qui suit est un jugement [N0]. Il vient de deux refus d'une même personne sur un même visuel (13.12.2026) et de ses verdicts antérieurs sur les rendus à plat. Aucun dossier du profil ne porte encore de recherche sur les visuels de fête ni sur le goût d'un public d'enfants. Le banc de `graphiste` 2.8 (`CHANGELOG.md` du profil, § « `graphiste` 2.8 ») dira si elles tiennent.

## 1. Ligne de public, puis ligne de base

Avant toute direction, écrire quatre lignes :

- **Qui doit dire « trop bien »** : le public du visuel (un enfant de 10 ans et ses copains, des voisins, des collègues) et ce qu'il aime, d'après le brief (un sport, un jeu, un univers). Ce que le brief ne dit pas se couvre par des variantes et se demande dans la note. Un goût ne s'invente pas.
- **Qui lit les informations** : souvent quelqu'un d'autre (le parent). Il doit les trouver en 3 secondes.
- **Où on voit le visuel** : imprimé (cartable, frigo, panneau), envoyé sur téléphone, ou les deux.
- **L'énergie visée**, de 1 (faire-part sobre) à 5 (fête d'enfant, tournoi, fête de quartier). Une fête d'enfant vise 4 ou 5. L'énergie se juge sur le rendu (§ 8).

Puis la **ligne de base** de la fiche, version occasion : ce que donnerait un modèle de carte en ligne. Pour une fête d'enfant : un fond uni ou à rayons, un gros chiffre pour l'âge, un objet clipart posé (ballon, maillot, gâteau), des fanions et des confettis en bordure, un encadré blanc d'informations à libellés (« Quand ? », « Où ? »). C'est de cela qu'on s'écarte.

**Références** (étape 3 de la fiche) : des visuels que ce public regarde déjà, comme des couvertures de jeux, d'albums ou de BD, ou des affiches de son sport. On y prend un principe (mise en scène, énergie), jamais une apparence.

## 2. Une scène, pas un objet posé

- **Le héros est une scène ou un personnage en action**, dans un univers que le public reconnaît comme le sien : un terrain où l'on joue, un monde de jeu, une case de BD en mouvement. Un objet seul (maillot, ballon, panneau) au centre d'un fond uni, c'est la ligne de base.
- **Le prénom et l'âge font partie de la scène** : sur un maillot porté, au tableau du stade, en lettres construites dans l'univers. On ne les pose pas au-dessus comme le titre d'un écran.
- **Les variantes diffèrent par ce que la scène met au centre** : l'action (le but marqué), l'univers (le monde où l'on joue), la vedette (celui qui fête, en star), l'événement (le match de l'année).
- **Une variante au moins prend l'univers que le public aime le plus** d'après le brief. Si le brief ne le dit pas, elle pose une hypothèse franche, et la note la nomme.

## 3. Registre riche par défaut

- **Deux variantes sur trois au moins sortent de l'aplat vectoriel**, au choix de l'univers : image générée (`image.py`), 3D (Blender ou `studio3d.html`), illustration peinte, blocs façon voxel, pâte à modeler, papier découpé. Une seule variante peut rester en aplats, poussés jusqu'à leurs techniques (trame, repérage, encres). Si un outil manque, on le dit et le registre passe à son repli en code.
- **Le texte reste hors de l'image générée** (règle de la fiche) : prénom, âge et informations se posent en HTML ou SVG par-dessus, exacts et mesurables. Le prompt d'image ne contient aucune donnée de l'utilisateur, pas même le prénom de l'enfant.
- **L'atmosphère reste due**, comme en Mode A : la lumière d'un après-midi de match, les projecteurs d'une salle, le soleil d'un jardin.

## 4. Maximalisme maîtrisé

Le système reste unifié, la variété peut venir de plusieurs sources. L'unité est ce qui permet d'apprécier la variété [appui N2 — Post et al. 2016, produits, résumé seul lu ; dossier 1, entrée « Unifier d'abord, varier ensuite »].

- **Ce qui garde l'unité** : une palette en rampe (une dominante tirée de l'univers, deux ou trois accents vifs), un langage de formes, deux familles de polices au plus, une seule direction de lumière.
- **Ce qui est permis ici, et pas sur un écran** : plusieurs sources de variété à la fois ; un fond perdu ; des éléments qui sortent du cadre ou passent devant le titre ; rotation, perspective forcée, mouvement figé (flou, traînée, éclats) ; beaucoup d'éléments, tant que la scène les range au lieu de les éparpiller.
- **Ce qui reste un défaut** : le désordre (des éléments éparpillés sans scène ni direction), et les confettis ou les étoiles semés pour remplir.

## 5. Informations pratiques : un bloc, trois secondes

- **Exigées**, chacune tirée du brief : pour qui et pour quoi (prénom, âge, occasion) ; le jour avec sa date ; l'heure de début et de fin ; le lieu et son adresse ; la réponse attendue (à qui, comment, avant quand) ; ce qu'il faut apporter ou porter. Une information absente s'écrit `[À FOURNIR]`, de façon visible. Rien ne s'ajoute.
- **Un seul bloc**, dans un ordre fixe : quand, où, réponse. Il occupe 30 % de la surface au plus et s'intègre à la scène (ticket, panneau du stade, bulle, dos de maillot). Pas de cartes à libellés en capitales façon interface (« QUAND ? », « HORAIRE ») : c'est la grammaire d'un écran.
- **Lisible** : 4,5:1 sur son pire pixel, comme un texte courant [N1 transposé — WCAG 2.2, 1.4.3, écrit pour le web]. Au moins 13 px CSS sur un A5 de 559 px de large, soit environ 10 pt à l'impression [N0]. La lisibilité en niveaux de gris n'est due que si le brief annonce une impression en noir et blanc.

## 6. Support et livraison

- **Cadres** : le format du support, à 96 px CSS par pouce. A5 portrait : 559 × 794. A4 : 794 × 1123. Carré pour une messagerie : 1080 × 1080. Les trois variantes ont le même format et les mêmes informations.
- **Impression** : un fond perdu de 3 mm autour du format, et le texte à 5 mm au moins du bord coupé. Le rendu final se fait à 300 ppp, en PNG et en PDF (A5 sans fond perdu : 1 748 × 2 480 px) [N0 — pratique d'imprimerie courante, non sourcée ici]. Pour une impression à la maison, le dire : l'imprimante ne va pas jusqu'au bord, le fond perdu sert alors de marge.
- **Mesures** : `mesures.js` sur les cadres. `contraste`, `deborde`, `horsCadre`, `chevauche` et `polices` doivent sortir vides (un très grand texte se juge sur son tracé). `ciblesSous24`, `ciblesSous44`, `sousLePli`, `finition` et `zonesSysteme` sont sans objet.

## 7. Droit d'auteur, marques, personnes

- **Rien d'existant** : ni personnage, ni logo, ni maillot officiel, ni blason (club, équipe nationale, jeu vidéo, dessin animé), ni marque d'équipement, ni joueur réel, même si l'enfant les aime. On peut prendre les couleurs d'un club ou un style (blocs, BD, manga) ; pas son écusson ni ses personnages. Un univers en blocs ne reprend ni les textures, ni l'interface, ni la police d'un jeu existant.
- **Le lieu** : son nom et son adresse sont du texte, tirés du brief. Son logo n'entre que s'il est joint au brief.
- **Les personnes** : pas de photo de l'enfant sans qu'elle soit jointe au brief, et jamais dans un prompt d'image.

## 8. Critique : ce qui change

Les questions ci-dessous remplacent les questions 4 et 12 de la grille de la fiche, ainsi que le « test décisif » des signes du générique. La liste de signes du § « Signes propres aux visuels d'occasion » s'ajoute à celle de la fiche.

- **Réduit à 25 %** : voit-on une action ou un personnage, et le prénom ou l'âge ? Si non, la scène manque.
- **Test de l'occasion** : remplacer le prénom, l'âge et le thème par ceux d'une autre fête (départ à la retraite, mariage). Si l'affiche tient encore, c'est un modèle : rattacher la scène à ce public.
- **Test du public** : l'énergie visée (§ 1) se voit-elle sans légende, par le mouvement, la couleur, la densité ? Un visuel d'énergie 2 pour une cible à 5 se refait. Le décorer ne suffit pas.
- **Trois secondes** : sur la découpe du seul bloc d'informations, lit-on le jour, l'heure, le lieu et la réponse, dans cet ordre ?
- **Ligne de base** : la variante partage-t-elle deux traits avec la ligne de base (§ 1) ? Si oui, la refaire sur ces axes.

**Signes propres aux visuels d'occasion** : un objet clipart seul au centre ; le chiffre de l'âge en géant comme seul héros ; une guirlande de fanions en haut ; des confettis, étoiles ou éclairs semés sans source ; un encadré blanc arrondi à libellés ; un fond à rayons de soleil sans scène ; la même police d'affiche à bords ronds sur tous les titres de la planche. Comme dans la fiche, un trait de cette liste passe si la scène le porte et que la note le dit.
