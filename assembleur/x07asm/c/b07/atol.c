/* Basic07 : voir b07rt.h */
#include "b07rt.h"

long b07_atol(const char *s)            /* INPUT #c, entier : comme VAL, partie entière */
{
    long v = 0;
    int neg = 0;
    while (*s == ' ')
        s++;
    if (*s == '-' || *s == '+')
        neg = *s++ == '-';
    for (; *s >= '0' && *s <= '9'; s++)
        v = v * 10 + (*s - '0');
    return neg ? -v : v;
}
