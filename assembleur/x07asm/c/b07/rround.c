/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_rround(real *r, const real *a)    /* entier le plus proche : INT(x + 0.5) */
{
    real h;
    r_set(&h, ".5");
    r_add(r, a, &h);
    r_intp(r, r);
}
