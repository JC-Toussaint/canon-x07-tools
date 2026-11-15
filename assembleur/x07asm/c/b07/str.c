/* Basic07 : voir b07rt.h */
#include "b07rt.h"

static const unsigned long tens[] = {1000000000UL, 100000000UL, 10000000UL, 1000000UL,
                                     100000UL, 10000UL, 1000UL, 100UL, 10UL, 1UL};

const char *b07_str(char *t, long v)    /* sans division 32 bits : soustractions */
{
    unsigned long u = v < 0 ? -(unsigned long)v : (unsigned long)v;
    int i = 0, k;
    char d, started = 0;
    if (v < 0)
        t[i++] = '-';
    for (k = 0; k < 10; k++) {
        d = '0';
        while (u >= tens[k]) {
            u -= tens[k];
            d++;
        }
        if (d != '0' || started || k == 9) {
            t[i++] = d;
            started = 1;
        }
    }
    t[i] = 0;
    return t;
}
