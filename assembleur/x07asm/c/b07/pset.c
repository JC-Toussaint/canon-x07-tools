/* Basic07 : voir b07rt.h */
#include "b07rt.h"

#define IN(x, y) ((unsigned int)(x) < 120 && (unsigned int)(y) < 32)

void b07_pset(int x, int y, int c)     /* hors de l'écran : rien */
{
    if (!IN(x, y))
        return;
    if (c)
        pset(x, y);
    else
        preset(x, y);
}
