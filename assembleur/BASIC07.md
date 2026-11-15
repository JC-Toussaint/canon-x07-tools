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
| Points forts | une version en BASIC du X-07 ; fichiers en RAM | `TYPE`, `BYVAL`, tableaux de toute taille en paramètre ; mêmes programmes que sur la TI-89 |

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
| `SAVE`, `LOAD`, `KILL` | pas encore |
| `ISIN`, `ICOS` | `SIN`, `COS` en réels |
| STRING de 255 caractères par défaut | 80 (la RAM du X-07 est petite) ; `STRING * n` jusqu'à 255 |

Les mots de Basic89 absents sont refusés avec un message qui dit quoi écrire à la place.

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

- Pas encore de fichiers en RAM (`OPEN`, `PRINT #`…).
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
                       spirale, rectangles), chasse.b07 (jeu : flèches, INKEY$, RND, BEEP)
tests/test_b07.py      traduction, erreurs, exécution, graphismes, débogueur
```
