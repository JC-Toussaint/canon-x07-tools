/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_right(char *t, int cap, const char *s, int n)
{
    int l = strlen(s);
    if (n < 0)
        n = 0;
    if (n > l)
        n = l;
    return b07_sset(t, cap, s + (l - n));
}
