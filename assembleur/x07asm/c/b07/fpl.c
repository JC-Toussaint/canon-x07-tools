/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_fpl(int channel, long v)       /* PRINT #c, nombre entier */
{
    char b[12];
    f_puts(channel, b07_str(b, v));
}
