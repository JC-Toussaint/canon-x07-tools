/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_cat(char *t, int cap, const char *a, const char *b)
{
    int la = strlen(a), lb = strlen(b), k;
    if (la > cap - 1)
        la = cap - 1;
    if (lb > cap - 1 - la)
        lb = cap - 1 - la;
    for (k = lb - 1; k >= 0; k--)       /* b d'abord : t peut être b (t = a + t) */
        t[la + k] = b[k];
    if (t != a)
        for (k = 0; k < la; k++)
            t[k] = a[k];
    t[la + lb] = 0;
    return t;
}
