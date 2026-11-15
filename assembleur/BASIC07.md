# Basic07 : le Basic89 de la TI-89, pour le Canon X-07

**Basic07** (fichiers `.b07`) est le langage Basic89 du projet Ti89-ide, adapté au X-07. C'est un BASIC structuré : blocs, `SUB` et `FUNCTION`, records `TYPE`, passage des paramètres `BYREF` / `BYVAL`. Le traducteur (`x07asm/b07.py`) en fait du C, que SDCC compile comme un programme C ([C.md](C.md)).

```basic
DIM r AS REAL, nom AS STRING * 12

FUNCTION surface(rayon AS REAL) AS REAL
  RETURN PI * rayon ^ 2
END FUNCTION

CLS
INPUT "Rayon ? "; r
PRINT "Surface "; surface(r)
```

```sh
python3 x07asm.py run exemples/b07/courbes.b07 --fenetre     # dans la fenêtre
python3 x07asm.py ide exemples/b07/params.b07                # éditeur-débogueur
python3 x07asm.py b07 exemples/b07/params.b07 -f bin,lst     # C produit (params_b07.c), binaire, listing
python3 x07asm.py send exemples/b07/chasse.b07 --ram 16 --port /dev/ttyUSB0
```

Les commandes `run`, `send`, `debug`, `ide`, `emu --charger` et `c` acceptent les `.b07`. Les messages d'erreur, les points d'arrêt et le pas à pas portent sur les lignes du `.b07`. Le débogueur montre les variables avec leurs noms BASIC : les textes en clair, les réels en nombres, un paramètre BYREF par sa valeur ([DEBOGUEUR.md](DEBOGUEUR.md#programmes-c-et-quick-c)).

## Quel BASIC choisir ?

Le X-07 a maintenant deux BASIC structurés :

| | QuickBASIC (`.qbas`, [QBASIC.md](QBASIC.md)) | Basic07 (`.b07`) |
|---|---|---|
| Règles | celles du QuickBASIC 4.5 : paramètres BYREF par défaut | celles de Basic89 : sans mot-clé, la variable de l'appelant ne change pas |
| Résultat | BASIC du X-07 (tapé ou lu par la ROM), ou assembleur direct | C, compilé par SDCC |
| Points forts | une version en BASIC du X-07 | `TYPE`, `BYVAL`, tableaux de toute taille en paramètre ; mêmes programmes que sur la TI-89 |
| Fichiers en RAM | oui | oui, les mêmes : chacun relit ce que l'autre a écrit |

Un programme Basic89 de la TI-89 passe sur le X-07 en changeant l'écran (20 × 4, 120 × 32 points), les touches et les nombres à virgule (voir plus bas).

## Le langage

| | |
|---|---|
| Types | `INTEGER` (16 bits), `LONG` (32 bits), `BOOLEAN`, `REAL` (réel en double précision du X-07 : 14 chiffres, calcul décimal par la ROM, comme le BASIC), `STRING` (80 caractères au plus ; `STRING * n` : n, jusqu'à 255 ; ce qui dépasse est coupé) ; tableaux `DIM a(10) AS INTEGER` (indices 0 à 10), `DIM m(3, 5) AS REAL` ; records `TYPE Point` / `x AS REAL` / `END TYPE`, utilisés par `p.x`, copiés par `a = b`. Toute variable se déclare par `DIM` ; `DIM` la met à 0 sauf `= valeur` |
| Déclarations | `DIM`, `CONST` (plusieurs par ligne ; `CONST G = 9.81` est un réel), `INCLUDE "fichier.b07"`, `SUB nom(p AS INTEGER, ...)` ... `END SUB`, `FUNCTION nom(...) AS REAL` ... `RETURN valeur` ... `END FUNCTION` ; une FUNCTION qui rend une STRING peut finir par `$`. Un `DIM` hors d'une SUB déclare une variable globale |
| Paramètres | sans mot-clé, la SUB ne change pas la variable de l'appelant : les nombres sont copiés, les STRING et les TYPE sont en lecture seule (sans copie). `BYREF n AS INTEGER` : la SUB change la variable de l'appelant (donnez une variable, un élément ou un champ, du même type). `BYVAL` : une copie modifiable (`BYVAL t AS STRING * 20` : 20 caractères au plus). Tableaux : `a() AS INTEGER`, `m(,) AS REAL`, toujours par adresse, de toute taille : `UBOUND(a [, dimension])` |
| Contrôle | `IF ... THEN` / `ELSEIF` / `ELSE` / `END IF` (ou sur une ligne), `FOR ... TO ... STEP` / `NEXT` (compteur INTEGER ou LONG), `DO [WHILE\|UNTIL]` / `LOOP [WHILE\|UNTIL]`, `WHILE` / `WEND`, `SELECT CASE` / `CASE 1, 3 TO 5, IS > 10` / `CASE ELSE` / `END SELECT` (sur un nombre, un réel ou un texte), `EXIT FOR\|DO\|WHILE\|SUB\|FUNCTION`, `END` ; `:` sépare les instructions |
| Opérateurs | `+ - * / \ MOD ^`, `+` joint les textes (`s += "x"` ajoute), `= <> < > <= >=` (aussi sur les textes), `AND OR NOT`, `x += 1`, `-=`, `*=`, `/=` ; nombres `12`, `2.5`, `1E-3`, `&H1F`, `&B101` |
| Écran | `CLS`, `PRINT a; "texte"; b` (`,` : un espace), `INPUT "Nom ? "; v`, `LOCATE ligne, colonne` (1-4, 1-20), `PSET x, y [, c]`, `LINE x1, y1, x2, y2 [, c]`, `BOX x1, y1, x2, y2 [, c] [FILL]`, `CIRCLE x, y, r [, c]` : x de 0 à 119, y de 0 à 31, `c` = 0 efface ; ce qui sort de l'écran est coupé |
| Clavier, son | `INKEY$` (la touche enfoncée, ou `""`), `GETKEY()` (attend une touche, rend son code ; flèches 28 à 31), `WAITKEY`, `BEEP` ou `BEEP note, durée` (note 1-4095, durée en 1/20 s) |
| Fichiers | `OPEN "nom" FOR INPUT\|OUTPUT\|APPEND AS #1 [SIZE n]`, `PRINT #1, ...`, `WRITE #1, a, b`, `INPUT #1, a, b`, `LINE INPUT #1, s`, `EOF(1)`, `KILL "nom"`, `CLOSE`, `FILESPACE n` : voir plus bas |
| Fonctions | `RND(n)` (0 à n-1), `ABS`, `MIN`, `MAX`, `INT` (partie entière par défaut), `FIX` (tronquée), `ROUND`, `SQR`, `SIN`, `COS`, `TAN`, `ATN` (radians), `EXP`, `LOG` (népérien), `PI` ; textes : `LEN`, `LEFT$`, `RIGHT$`, `MID$(s, début [, n])`, `UCASE$`, `LCASE$`, `INSTR(s, cherché)`, `CHR$`, `ASC`, `STR$(nombre)`, `VAL(texte)` (un réel) |

**Nombres :**
- un entier mêlé à un réel devient réel (`x * 2`) ; un réel rangé dans un entier est arrondi par défaut, comme `INT` (`OV Error` au-delà de -32 768 à 32 767 pour un INTEGER) ;
- entre deux entiers, `/` est la division entière, comme en Basic89 : `1 / 3` vaut 0, `1 / 3.0` vaut 0,333… ;
- les constantes (`2.5`, `1E-3`, et les entiers mêlés aux réels) sont converties **à la compilation** par la routine `FIN` de la ROM : elles ne coûtent rien à l'exécution ;
- `PRINT` et `STR$` écrivent les nombres sans espace autour (`PRINT "n="; 5` donne `n=5`).

## Différences avec Basic89 (TI-89)

| Basic89 | Basic07 |
|---|---|
| `FIXED` (virgule fixe 16.16) | `REAL` : les réels de la ROM, 14 chiffres |
| écran 160 × 100, gris, `SCREEN BUFFERED` / `FLIP` | 120 × 32 points noir et blanc, dessin direct ; `PSET x, y, 0` efface |
| `KEYDOWN(KEY_LEFT)`, plusieurs touches à la fois | `INKEY$` et `GETKEY()` : une touche à la fois |
| `IMAGE`, `SPRITE`, `TILESET`, `MAP`, `COLLIDE` | absents (le dessin passe par le second processeur, point par point) |
| `SOUND`, `PLAY` | `BEEP note, durée` |
| `WAITFRAME`, `DELAY`, `TICKS` | absents (pas d'horloge rapide) |
| `SAVE`, `LOAD` (variables de la calculatrice) | fichiers en RAM du X-07, en texte : `OPEN`, `PRINT #`, `INPUT #` ; `KILL` supprime un fichier |
| `ISIN`, `ICOS` | `SIN`, `COS` en réels |
| STRING de 255 caractères par défaut | 80 (la RAM du X-07 est petite) ; `STRING * n` jusqu'à 255 |

Les mots de Basic89 absents sont refusés avec un message qui dit quoi écrire à la place.

## Fichiers en RAM

Ce sont les fichiers du X-07 ([FICHIERS.md](FICHIERS.md)) : ils **survivent à l'extinction**, et le BASIC du X-07, le C et le Quick C relisent ce qu'un programme Basic07 a écrit, et inversement. Ils contiennent du texte, une ligne finissant par CR LF, comme avec `PRINT #` en BASIC.

```basic
DIM nom AS STRING * 10, note AS REAL
OPEN "notes" FOR APPEND AS #1 SIZE 600     ' créé s'il n'existe pas
WRITE #1, "zoe", 14.5                      ' une ligne : « zoe,14.5 »
OPEN "notes" FOR INPUT AS #2
WHILE NOT EOF(2)
  INPUT #2, nom, note
  PRINT nom; " "; note
WEND
```

| | |
|---|---|
| `OPEN nom FOR mode AS #c [SIZE n]` | ouvre le fichier `nom` (6 caractères au plus, mis en majuscules) sur le canal 1 à 5. `INPUT` : lecture depuis le début (`NE Error` s'il n'existe pas) ; `OUTPUT` : fichier vidé ; `APPEND` : écriture après les données. En écriture, le fichier est créé s'il n'existe pas, avec `n` octets (256 par défaut) : comme sur le X-07, sa taille ne change plus, et écrire au-delà donne `IO Error` |
| `PRINT #c, a; " "; b` | écrit comme `PRINT` à l'écran : `;` colle, `,` met un espace, une fin de ligne sauf après `;` ou `,` |
| `WRITE #c, a, b, s` | écrit les valeurs séparées par des virgules, puis une fin de ligne : `INPUT #` les relit une par une |
| `INPUT #c, a, b, s` | lit les valeurs suivantes, séparées par des espaces, des virgules, des points-virgules ou des fins de ligne, comme `INPUT #` du X-07 ; `IO Error` au-delà de la fin |
| `LINE INPUT #c, s` | lit toute la ligne suivante (espaces et virgules compris) dans une STRING. Après un `INPUT #`, c'est bien la ligne suivante : `INPUT #` passe la fin de ligne qui suit sa dernière valeur (le BASIC du X-07, lui, s'arrête avant, et son `LINE INPUT #` lit alors une ligne vide) |
| `EOF(c)` | vrai à la fin du fichier |
| `KILL nom` | supprime le fichier (`NE Error` s'il n'existe pas) |
| `CLOSE`, `CLOSE #c` | acceptés, sans effet : le X-07 ne ferme pas ses fichiers |
| `FILESPACE n` | en tête du programme : taille de la zone des fichiers (1 024 octets par défaut), réservée par `FSET` à la première ouverture. Chaque fichier y prend sa taille plus 14 octets (`OM Error` sinon) |

Le programme est placé sous la zone des fichiers, en haut de la RAM : le `CLEAR` affiché par la commande `b07` en tient compte. Pour savoir si un fichier existe, ouvrez-le `FOR APPEND` (il est créé s'il manque), puis `FOR INPUT`. Une valeur lue par `INPUT #` s'arrête au premier espace ou à la première virgule : pour un texte qui en contient, écrivez-le seul sur sa ligne et relisez-le par `LINE INPUT #`.

Exemples : `exemples/b07/notes.b07`, un carnet de notes qui s'allonge d'un lancement à l'autre, et `exemples/b07/depenses.b07`, un carnet de dépenses (menu, libellés relus par `LINE INPUT #`, totaux par catégorie, effacement par `KILL`).

## Ce que fait le traducteur

```basic
y = x * k + g
```
devient (voir `python3 x07asm.py b07`)
```c
bv_y = *(r_add(&b07_r2, (r_mul(&b07_r1, &bv_x, (r_int(&b07_r0, bv_k), &b07_r0)), &b07_r1), &bv_g), &b07_r2);
```

- **Noms** : variables `bv_nom`, procédures `bs_nom`, types `bt_Nom` ; `b07_` pour la bibliothèque et les temporaires.
- **Réels** : une expression réelle est une suite d'appels de la ROM reliés par l'opérateur virgule, qui vaut l'adresse du résultat. Les résultats intermédiaires vont dans des temporaires (`b07_r0`…), sur la pile dans une SUB : la récursivité reste possible.
- **Paramètres** : SDCC ne passe ni ne rend de structure. Un réel ou un TYPE passé par valeur arrive donc par son adresse, et la SUB en fait une copie ; une FUNCTION qui rend un réel reçoit l'adresse du résultat. Un tableau en paramètre arrive comme l'adresse de son premier élément suivie de ses tailles : le traducteur calcule lui-même la place d'un élément (SDCC ne connaît pas les tableaux de taille variable du C99).
- **Lignes** : une directive `#line` avant chaque instruction renvoie à la ligne du `.b07`.

**Taille :** la bibliothèque (`x07asm/c/b07/`) a une fonction par fichier, et l'éditeur de liens ne prend que celles dont le programme se sert : `PRINT 1` fait 1 Ko, démarrage compris. Les calculs en réels prennent de la place (une quinzaine d'octets par opération) : `exemples/b07/params.b07` fait 5,9 Ko, `courbes.b07` 4 Ko.

## Limites

- Le compteur d'un `FOR` est un INTEGER ou un LONG, pas un REAL : écrivez `FOR k = 0 TO 20` puis `t = k / 10.0`.
- Une FUNCTION ne rend pas de TYPE (passez-le BYREF à une SUB).
- Pas de vérification des indices de tableau, comme en C.
- Le débogueur montre un TYPE en octets, sans le détail de ses champs.

## Fichiers

```
x07asm/b07.py          traducteur Basic07 -> C
x07asm/c/b07rt.h       bibliothèque : déclarations
x07asm/c/b07/          bibliothèque : une fonction (ou un petit groupe) par fichier
exemples/b07/          bonjour.b07 (saisie, FUNCTION, réels), params.b07 (BYREF, BYVAL,
                       tableaux, TYPE : le params.b89 de la TI-89), courbes.b07 (sinus,
                       spirale, rectangles), chasse.b07 (jeu : flèches, INKEY$, RND, BEEP),
                       notes.b07 (carnet de notes dans un fichier en RAM),
                       depenses.b07 (carnet de dépenses : menu, catégories, totaux, KILL),
                       briques.b07 (casse-briques : BOX FILL, effacement, raquette)
tests/test_b07.py      traduction, erreurs, exécution, graphismes, fichiers, débogueur
```
