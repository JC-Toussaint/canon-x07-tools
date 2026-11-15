/* Basic07 : voir b07rt.h */
#include "b07rt.h"

static unsigned int state;

static unsigned char refresh(void) __naked
{
    __asm
        ld      a, r                    ; registre de rafraîchissement : graine
        ret
    __endasm;
}

int b07_rnd(int n)                      /* 0 à n - 1 */
{
    if (!state)
        state = 0x2F00u | refresh() | 1;
    state ^= state << 7;                /* xorshift 16 bits */
    state ^= state >> 9;
    state ^= state << 8;
    return n > 0 ? (int)(state % (unsigned int)n) : 0;
}
