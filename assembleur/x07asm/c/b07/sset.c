/* Basic07 : voir b07rt.h */
#include "b07rt.h"

char *b07_sset(char *d, int cap, const char *s)
{
    int n = 0;
    if (d == s)
        return d;
    while (s[n] && n < cap - 1) {       /* s peut être d + k : copie vers l'avant */
        d[n] = s[n];
        n++;
    }
    d[n] = 0;
    return d;
}

char *b07_sappend(char *d, int cap, const char *s)
{
    int l = strlen(d);
    b07_sset(d + l, cap - l, s);
    return d;
}
