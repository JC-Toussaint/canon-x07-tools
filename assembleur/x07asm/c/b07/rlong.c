/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_rlong(real *r, long n)        /* LONG -> réel */
{
    real t;
    if (n >= -32768L && n <= 32767L) {
        r_int(r, (int)n);
        return;
    }
    b07_rlong(r, n / 10000);
    r_int(&t, 10000);
    r_mul(r, r, &t);
    r_int(&t, (int)(n % 10000));
    r_add(r, r, &t);
}
