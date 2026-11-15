/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_ucase(char *t, int cap, const char *s)
{
    int k = 0;
    for (; s[k] && k < cap - 1; k++)
        t[k] = (s[k] >= 'a' && s[k] <= 'z') ? s[k] - 32 : s[k];
    t[k] = 0;
    return t;
}

const char *b07_lcase(char *t, int cap, const char *s)
{
    int k = 0;
    for (; s[k] && k < cap - 1; k++)
        t[k] = (s[k] >= 'A' && s[k] <= 'Z') ? s[k] + 32 : s[k];
    t[k] = 0;
    return t;
}
