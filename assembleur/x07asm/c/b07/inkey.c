/* Basic07 : voir b07rt.h */
#include "b07rt.h"

const char *b07_inkey(char *t)
{
    t[0] = inkey();
    t[1] = 0;
    return t;
}
