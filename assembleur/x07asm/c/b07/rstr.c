/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_rstr(char *t, const real *a)
{
    char b[26];
    const char *s = r_str(b, a);
    if (*s == ' ')                      /* STR$ du X-07 : espace devant un positif */
        s++;
    return b07_sset(t, 26, s);
}
