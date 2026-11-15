/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_val(real *r, const char *s)
{
    while (*s == ' ')
        s++;
    if ((*s >= '0' && *s <= '9') || *s == '-' || *s == '+' || *s == '.')
        r_set(r, s);
    else
        r_int(r, 0);                    /* VAL("abc") = 0, comme en BASIC */
}
