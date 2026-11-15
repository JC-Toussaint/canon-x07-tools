/* Basic07 : voir b07rt.h */
#include "b07rt.h"

int b07_rtoi(const real *a)             /* partie entière par défaut, OV au-delà */
{
    real t;
    r_intp(&t, a);
    return r_toint(&t);
}
