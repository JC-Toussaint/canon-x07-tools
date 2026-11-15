/* Basic07 : voir b07rt.h */
#include "b07rt.h"

void b07_fpr(int channel, const real *a)    /* PRINT #c, réel */
{
    char b[26];
    f_puts(channel, b07_rstr(b, a));
}
