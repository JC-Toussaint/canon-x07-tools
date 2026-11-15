/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_locate(int row, int col)       /* ligne 1-4, colonne 1-20 */
{
    if (row < 1) row = 1;
    if (row > 4) row = 4;
    if (col < 1) col = 1;
    if (col > 20) col = 20;
    locate(col - 1, row - 1);
}
