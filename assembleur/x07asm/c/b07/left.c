/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_left(char *t, int cap, const char *s, int n)
{
    int l = strlen(s), k;
    if (n < 0)
        n = 0;
    if (n > l)
        n = l;
    if (n > cap - 1)
        n = cap - 1;
    for (k = 0; k < n; k++)
        t[k] = s[k];
    t[n] = 0;
    return t;
}
