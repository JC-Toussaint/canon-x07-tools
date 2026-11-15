/* Basic07 : bibliothèque des programmes traduits en C par x07asm/b07.py.
 *
 * Une fonction (ou un petit groupe) par fichier de c/b07/, tous réunis dans
 * x07.lib : un programme n'emporte que ce qu'il utilise.
 *
 * Chaînes : une variable STRING est un tableau de char de taille fixe
 * (STRING * n : n + 1 octets).  Les résultats intermédiaires vont dans des
 * tampons temporaires choisis par le compilateur ; cap est la taille du tampon
 * de destination, zéro final compris : ce qui dépasse est coupé.
 */
#ifndef B07RT_H
#define B07RT_H

#include "x07.h"

int putchar(int c);
void exit(int status);
void *memset(void *s, int c, unsigned int n);
int strcmp(const char *a, const char *b);
unsigned int strlen(const char *s);

/* chaînes */
char *b07_sset(char *d, int cap, const char *s);
char *b07_sappend(char *d, int cap, const char *s);
const char *b07_cat(char *t, int cap, const char *a, const char *b);
const char *b07_left(char *t, int cap, const char *s, int n);
const char *b07_right(char *t, int cap, const char *s, int n);
const char *b07_mid(char *t, int cap, const char *s, int start, int n);
const char *b07_str(char *t, long v);
const char *b07_rstr(char *t, const real *a);
const char *b07_chr(char *t, int c);
const char *b07_ucase(char *t, int cap, const char *s);
const char *b07_lcase(char *t, int cap, const char *s);
int b07_instr(const char *s, const char *f);
void b07_val(real *r, const char *s);
const char *b07_inkey(char *t);

/* nombres */
int b07_rnd(int n);
void b07_rlong(real *r, long n);
int b07_rtoi(const real *a);
long b07_rtol(const real *a);
void b07_rmin(real *r, const real *a, const real *b);
void b07_rmax(real *r, const real *a, const real *b);
void b07_rround(real *r, const real *a);
long b07_labs(long a);
long b07_lmin(long a, long b);
long b07_lmax(long a, long b);

/* écran, clavier */
void b07_pl(long v);
void b07_pr(const real *a);
void b07_locate(int row, int col);
long b07_inl(void);
void b07_inr(real *r);

/* fichiers en RAM (x07.h : f_open, f_puts, f_tok...) */
void b07_fpl(int channel, long v);
void b07_fpr(int channel, const real *a);
long b07_atol(const char *s);

/* graphismes : tout est coupé aux bords de l'écran (120 x 32) */
void b07_pset(int x, int y, int c);
void b07_line(int x1, int y1, int x2, int y2, int c);
void b07_box(int x1, int y1, int x2, int y2, int c, int fill);
void b07_circle(int x, int y, int r, int c);

#endif
