/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_inr(real *r)
{
    char b[24];
    input(b, sizeof b);
    b07_val(r, b);
}
