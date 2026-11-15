/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_rmin(real *r, const real *a, const real *b)
{
    *r = r_cmp(a, b) <= 0 ? *a : *b;
}

void b07_rmax(real *r, const real *a, const real *b)
{
    *r = r_cmp(a, b) >= 0 ? *a : *b;
}
