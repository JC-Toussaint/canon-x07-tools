/* Basic07 : voir b07rt.h */
#include "b07rt.h"

#define IN(x, y) ((unsigned int)(x) < 120 && (unsigned int)(y) < 32)

void b07_circle(int x, int y, int r, int c)
{
    int dx, dy, err;
    if (r < 0)
        return;
    if (c && r > 0 && IN(x - r, y - r) && IN(x + r, y + r)) {
        circle(x, y, r);
        return;
    }
    dx = r;                             /* cercle de Bresenham, 8 octants */
    dy = 0;
    err = 1 - r;
    while (dx >= dy) {
        b07_pset(x + dx, y + dy, c); b07_pset(x - dx, y + dy, c);
        b07_pset(x + dx, y - dy, c); b07_pset(x - dx, y - dy, c);
        b07_pset(x + dy, y + dx, c); b07_pset(x - dy, y + dx, c);
        b07_pset(x + dy, y - dx, c); b07_pset(x - dy, y - dx, c);
        dy++;
        if (err < 0)
            err += 2 * dy + 1;
        else {
            dx--;
            err += 2 * (dy - dx) + 1;
        }
    }
}
