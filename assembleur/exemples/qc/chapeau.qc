/* Surface en relief, en Quick C : le « chapeau » z = sin(r) / r.
   python3 x07asm.py run exemples/qc/chapeau.qc --fenetre

   La surface est tracée par lignes, de l'avant vers l'arrière ; haut[] garde,
   pour chaque colonne de l'écran, le point le plus haut déjà dessiné : ce qui
   tombe dessous est caché par l'avant, et n'est pas tracé.

   Les réels ne servent qu'à calculer les hauteurs, une fois pour toutes : la
   surface est symétrique en x et en y, un quart suffit.  Le tracé se fait
   ensuite en entiers.  Pendant le calcul, un trait avance en bas de l'écran ;
   puis une touche pour finir. */
#include <stdio.h>

#define LIGNES  5                    /* lignes calculées : y de 0 à 4 */
#define POINTS  16                   /* points calculés par ligne : x de 0 à 15 */
#define PAS     4                    /* colonnes entre deux points calculés */
#define BORD    59                   /* la surface va des colonnes 60-BORD à 60+BORD */
#define ECART   2                    /* lignes d'écran entre deux tracés */
#define BAS     29                   /* ligne d'écran du premier plan */
#define PAS_X   0.6                  /* écart en x entre deux points */
#define PAS_Y   1.3                  /* écart en y entre deux lignes */
#define HAUTEUR 19                   /* hauteur du sommet, en points */

static signed char z[LIGNES][POINTS];
static unsigned char haut[120];

static void calculer(void)
{
    real x, y, r;
    int i, j;
    for (j = 0; j < LIGNES; j++) {
        y = j * PAS_Y;
        for (i = 0; i < POINTS; i++) {
            x = i * PAS_X;
            r = sqrt(x * x + y * y);
            if (r == 0)
                z[j][i] = HAUTEUR;              /* sin(r) / r tend vers 1 */
            else
                z[j][i] = floor(HAUTEUR * sin(r) / r + 0.5);
        }
        line(0, 31, (j + 1) * 119 / LIGNES, 31);
        x07_break();                            /* BREAK arrête le calcul */
    }
}

/* hauteur à d colonnes du centre, ligne j : entre deux points calculés, on
   suit la droite qui les joint (+ 4 puis - 4 : division d'un nombre positif,
   les creux descendent à -4) */
static int hauteur(int j, int d)
{
    int i = d / PAS, reste = d % PAS;
    return (z[j][i] * (PAS - reste) + z[j][i + 1] * reste + 4 * PAS + PAS / 2) / PAS - 4;
}

static void tracer(void)
{
    int c, j, k, y, avant = 0, fin;
    for (c = 0; c < 120; c++)
        haut[c] = 32;
    for (j = LIGNES - 1; j > -LIGNES; j--) {    /* de l'avant vers l'arrière */
        for (c = 60 - BORD; c <= 60 + BORD; c++) {
            y = BAS - (LIGNES - 1 - j) * ECART
                - hauteur(j < 0 ? -j : j, c < 60 ? 60 - c : c - 60);
            if (c == 60 - BORD)
                avant = y;
            /* du point précédent à celui-ci, sans la partie cachée */
            k = avant < y ? avant + 1 : y;
            fin = avant > y ? avant - 1 : y;
            for (; k <= fin; k++)
                if (k >= 0 && k < haut[c])
                    pset(c, k);
            avant = y;
            if (y < haut[c])
                haut[c] = y < 0 ? 0 : y;
        }
    }
}

int main(void)
{
    cls();
    calculer();
    cls();
    tracer();
    getkey();
    cls();
    return 0;
}
