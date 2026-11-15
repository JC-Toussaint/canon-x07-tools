/* Basic07 : voir b07rt.h */
#include "b07rt.h"

int b07_instr(const char *s, const char *f)    /* position (1 = premier) ou 0 */
{
    int i, j;
    if (!*f)
        return 1;
    for (i = 0; s[i]; i++) {
        for (j = 0; f[j] && s[i + j] == f[j]; j++)
            ;
        if (!f[j])
            return i + 1;
    }
    return 0;
}
