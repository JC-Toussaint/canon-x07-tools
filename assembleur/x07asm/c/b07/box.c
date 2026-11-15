/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_box(int x1, int y1, int x2, int y2, int c, int fill)
{
    int t;
    if (x1 > x2) { t = x1; x1 = x2; x2 = t; }
    if (y1 > y2) { t = y1; y1 = y2; y2 = t; }
    if (fill) {
        for (t = y1; t <= y2; t++)
            b07_line(x1, t, x2, t, c);
        return;
    }
    b07_line(x1, y1, x2, y1, c);
    b07_line(x2, y1, x2, y2, c);
    b07_line(x2, y2, x1, y2, c);
    b07_line(x1, y2, x1, y1, c);
}
