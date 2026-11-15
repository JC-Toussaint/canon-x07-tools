/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_mid(char *t, int cap, const char *s, int start, int n)
{
    int l = strlen(s);
    if (start < 1)
        start = 1;
    if (start > l) {
        t[0] = 0;
        return t;
    }
    return b07_left(t, cap, s + (start - 1), n < 0 ? l : n);
}
