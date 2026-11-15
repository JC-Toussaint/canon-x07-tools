/* Basic07 : voir b07rt.h */
#include "b07rt.h"

#define IN(x, y) ((unsigned int)(x) < 120 && (unsigned int)(y) < 32)

static int iabs(int a) { return a < 0 ? -a : a; }

void b07_line(int x1, int y1, int x2, int y2, int c)
{
    int dx, dy, sx, sy, err, e2;
    if (c && IN(x1, y1) && IN(x2, y2)) {    /* dans l'écran : la ROM, rapide */
        line(x1, y1, x2, y2);
        return;
    }
    dx = iabs(x2 - x1);                 /* sinon, ou pour effacer : Bresenham */
    dy = -iabs(y2 - y1);
    sx = x1 < x2 ? 1 : -1;
    sy = y1 < y2 ? 1 : -1;
    err = dx + dy;
    for (;;) {
        b07_pset(x1, y1, c);
        if (x1 == x2 && y1 == y2)
            break;
        e2 = 2 * err;
        if (e2 >= dy) {
            err += dy;
            x1 += sx;
        }
        if (e2 <= dx) {
            err += dx;
            y1 += sy;
        }
    }
}
