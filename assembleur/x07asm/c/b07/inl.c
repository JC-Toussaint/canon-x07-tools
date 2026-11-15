/* Basic07 : voir b07rt.h */
#include "b07rt.h"

long b07_inl(void)
{
    char b[16];
    const char *s = b;
    long v = 0;
    int neg = 0;
    input(b, sizeof b);
    while (*s == ' ')
        s++;
    if (*s == '-' || *s == '+')
        neg = *s++ == '-';
    for (; *s >= '0' && *s <= '9'; s++)
        v = v * 10 + (*s - '0');
    return neg ? -v : v;
}
