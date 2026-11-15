/* Basic07 : voir b07rt.h */
#include "b07rt.h"

long b07_rtol(const real *a)
{
    real t;
    char b[26];
    const char *s;
    long v = 0;
    int neg = 0, n = 0;
    r_intp(&t, a);
    s = r_str(b, &t);
    while (*s == ' ')
        s++;
    if (*s == '-') {
        neg = 1;
        s++;
    }
    for (; *s >= '0' && *s <= '9'; s++) {
        if (++n > 10 || v > 214748364L)
            x07_raise(6);               /* OV Error */
        v = v * 10 + (*s - '0');
    }
    if (*s || v < 0)                    /* 1E+12... */
        x07_raise(6);
    return neg ? -v : v;
}
