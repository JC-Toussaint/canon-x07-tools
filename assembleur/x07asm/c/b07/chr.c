/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_chr(char *t, int c)
{
    t[0] = (char)c;
    t[1] = 0;
    return t;
}
