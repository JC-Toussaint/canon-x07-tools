"""Tests de Basic07 (.b07) : le Basic89 de la TI-89 pour le X-07, traduit en C
(x07asm/b07.py), compilé par SDCC et exécuté par la ROM (émulateur).  Passés si
SDCC ou la ROM manquent."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from x07asm import b07, ccomp, emu            # noqa: E402

has_rom = emu.rom_path() is not None
needs_rom = unittest.skipUnless(has_rom, "ROM_x07/x07.bin absente")
needs_sdcc = unittest.skipUnless(has_rom and shutil.which("sdcc"), "SDCC ou ROM absent")


def build(text, name="t.b07"):
    d = tempfile.mkdtemp()
    try:
        path = os.path.join(d, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return ccomp.build_c(path, "auto", top=0x3FF1, ram_top=0x3FFF)
    finally:
        shutil.rmtree(d)


def run(text, keys="", lines=()):
    prog = build(text)
    m = emu.prepare_binary(prog.mem, prog.entry, keys, list(lines), 16)
    m.run(60_000_000)
    return m


@needs_rom
class TestTranslation(unittest.TestCase):
    def tr(self, text):
        return b07.translate(text, "/tmp/t.b07")

    def test_lines_point_to_the_program(self):
        out = self.tr("DIM a AS INTEGER\na = 1\nPRINT a\n")
        self.assertIn('#line 2 "/tmp/t.b07"\n  bv_a = 1;', out)

    def test_reals_are_constants_and_pointers(self):
        out = self.tr("DIM x AS REAL\nx = x * 2.5 + 1\n")
        self.assertIn("static const real b07_k1 = {{0x41, 0x25,", out)   # FIN de la ROM
        self.assertIn("r_mul(&b07_r0, &bv_x, &b07_k1)", out)

    def test_no_return_after_return(self):
        out = self.tr("FUNCTION f(n AS INTEGER) AS INTEGER\n  RETURN n + 1\nEND FUNCTION\n")
        body = out.split("static int bs_f(int bv_n)\n{", 1)[1].split("}", 1)[0]
        self.assertEqual(body.count("return"), 1)

    def test_errors(self):
        for src, msg in (
            ("DIM x AS FIXED", "REAL"),
            ("IF KEYDOWN(KEY_LEFT) THEN CLS", "INKEY$"),
            ("SCREEN GRAY4", "gris"),
            ("SUB f(BYREF s AS STRING * 8)\nEND SUB", "seulement avec BYVAL"),
            ("SUB f(BYVAL t() AS INTEGER)\nEND SUB", "toujours passé par adresse"),
            ("CONST K = 2\nSUB f(BYREF n AS INTEGER)\nEND SUB\nf K", "est une CONST"),
            ("TYPE P\n v AS INTEGER\nEND TYPE\nSUB f(q AS P)\n q.v = 1\nEND SUB",
             "lecture seule"),
            ("SUB f(s AS STRING)\n s = \"a\"\nEND SUB", "paramètre STRING"),
            ("TYPE P\n v AS INTEGER\nEND TYPE\nFUNCTION f() AS P\nEND FUNCTION",
             "ne peut pas rendre un TYPE"),
            ("DIM n AS INTEGER\nCONST N = 3", "déjà une variable"),
            ("PRINT y", "non déclarée"),
            ("DIM s AS STRING\ns = 3", "STR$() et VAL()"),
            ("DIM x AS REAL\nPRINT x MOD 2", "MOD"),
            ("DIM r AS REAL\nFOR r = 1 TO 3\nNEXT", "INTEGER ou un LONG"),
            ('OPEN "f" FOR INPUT AS #6', "#1 à #5"),
            ('OPEN "f" FOR READ AS #1', "INPUT ou OUTPUT ou APPEND"),
            ("WRITE 1, 2", "WRITE #canal"),
            ("DIM n AS INTEGER\nLINE INPUT #1, n", "dans une STRING"),
            ("SAVE \"f\", x", "OPEN"),
        ):
            with self.subTest(src=src):
                with self.assertRaises(b07.B07Error) as e:
                    self.tr(src + "\n")
                self.assertIn(msg, e.exception.msg)


@needs_sdcc
class TestRun(unittest.TestCase):
    def test_parameters_types_and_records(self):
        m = run('''TYPE Player
  name AS STRING * 8
  score AS INTEGER
END TYPE
DIM team(2) AS Player, a AS INTEGER = 1, b AS INTEGER = 2, s AS STRING * 12
SUB swap(BYREF p AS INTEGER, BYREF q AS INTEGER)
  DIM t AS INTEGER
  t = p : p = q : q = t
END SUB
FUNCTION best(p() AS Player) AS INTEGER
  DIM k AS INTEGER, m AS INTEGER
  FOR k = 1 TO UBOUND(p)
    IF p(k).score > p(m).score THEN m = k
  NEXT
  RETURN m
END FUNCTION
SUB frame(BYREF t AS STRING)
  t = "[" + UCASE$(t) + "]"
END SUB
FUNCTION cut$(BYVAL t AS STRING * 3) AS STRING
  t += "zzz"
  RETURN t
END FUNCTION
FUNCTION moved(BYVAL q AS Player) AS INTEGER
  q.score = q.score + 1
  RETURN q.score
END FUNCTION
SUB shout(t() AS STRING)
  DIM k AS INTEGER
  FOR k = 0 TO UBOUND(t)
    t(k) = UCASE$(t(k)) + "!"
  NEXT
END SUB
SUB fillm(t(,) AS INTEGER)
  DIM i AS INTEGER, j AS INTEGER
  FOR i = 0 TO UBOUND(t, 1)
    FOR j = 0 TO UBOUND(t, 2)
      t(i, j) = i * 10 + j
    NEXT
  NEXT
END SUB
DIM w(2) AS STRING * 6, g(2, 3) AS INTEGER
team(0).name = "zoe" : team(0).score = 42
team(1).name = "max" : team(1).score = 77
team(2).name = "lea" : team(2).score = 15
swap a, b
s = "abc"
frame s
PRINT a; b; s; team(best(team)).name; cut$("abcdef")
PRINT moved(team(1)); team(1).score
w(0) = "ab" : w(1) = "cd" : w(2) = "efghij"
shout w
fillm g
PRINT w(0); w(1); w(2); g(2, 3); g(1, 2)
''')
        self.assertEqual(m.output(), "21[ABC]maxabc\n7877\nAB!CD!EFGHIJ2312\n")

    def test_control_flow_strings_and_reals(self):
        m = run('''CONST G = 9.81, N = 4
DIM i AS INTEGER, k AS LONG, r AS REAL, s AS STRING
FUNCTION kind$(n AS INTEGER) AS STRING
  SELECT CASE n
    CASE 0
      RETURN "zero"
    CASE 1, 2, 3
      RETURN "petit"
    CASE 4 TO 9
      RETURN "moyen"
    CASE IS >= 10
      RETURN "grand"
    CASE ELSE
      RETURN "negatif"
  END SELECT
END FUNCTION
FUNCTION hyp(u AS REAL, v AS REAL) AS REAL
  RETURN SQR(u ^ 2 + v ^ 2)
END FUNCTION
FUNCTION fact(n AS INTEGER) AS LONG
  IF n <= 1 THEN RETURN 1
  RETURN n * fact(n - 1)
END FUNCTION
SUB half(BYREF x AS REAL)
  x = x / 2
END SUB
PRINT kind$(0); kind$(2); kind$(7); kind$(12); kind$(-1)
DO
  i += 1
  IF i MOD 2 = 0 THEN k = k + i
LOOP UNTIL i >= 10
PRINT k; " "; 7 \\ 2; " "; -7 MOD 3; " "; 70000 * 2; " "; fact(12)
r = 3
half r
PRINT hyp(3, 4); " "; r; " "; G * 2; " "; 2 ^ 10; " "; 1 / 3.0
s = "Bonjour"
PRINT LEFT$(s, 3); RIGHT$(s, 4); INSTR(s, "jo"); ASC("A"); CHR$(66); LCASE$("XY")
r = VAL("12.5") * 2
i = r
PRINT r; i; INT(-1.5); FIX(-1.5); ROUND(2.5); ABS(-3.25); MIN(2, 1.5); MAX(3, 7)
IF r > 20 AND NOT (i < 0) THEN PRINT "ok" ELSE PRINT "non"
''')
        self.assertEqual(m.output(), "zeropetitmoyengrandnegatif\n"
                                     "30 3 -1 140000 479001600\n"
                                     "5 1.5 19.62 1024 .33333333333333\n"
                                     "Bonjour465Bxy\n"
                                     "2525-2-133.251.57\nok\n")

    def test_input_and_keys(self):
        m = run('''DIM nom AS STRING * 5, n AS INTEGER, x AS REAL, k AS STRING
INPUT "Nom ? "; nom
INPUT n
INPUT x
k = INKEY$
PRINT nom; n * 2; x * 2; ASC(k); GETKEY()
''', keys="AB", lines=["Alexandre", "21", "1.25"])
        self.assertEqual(m.output(), "Nom ? Alexandre\n21\n1.25\nAlexa422.56566\n")

    def test_ram_files(self):
        m = run('''FILESPACE 2000
DIM jour AS INTEGER, t AS REAL, nom AS STRING * 10, ligne AS STRING, n AS INTEGER
OPEN "releve" FOR OUTPUT AS #1 SIZE 300
PRINT #1, 12; " "; 18.5
WRITE #1, 14, -2.25, "max"
CLOSE #1
OPEN "releve" FOR APPEND AS #1
PRINT #1, "fin de releve"
OPEN "releve" FOR INPUT AS #2
INPUT #2, jour, t
PRINT jour; ":"; t
INPUT #2, jour, t, nom
PRINT jour; ":"; t; " "; nom
LINE INPUT #2, ligne
PRINT ligne; EOF(2)
OPEN "releve" FOR INPUT AS #3
WHILE NOT EOF(3)
  LINE INPUT #3, ligne
  n += 1
WEND
PRINT n
KILL "releve"
OPEN "releve" FOR INPUT AS #1
''')
        self.assertEqual(m.output(), "12:18.5\n14:-2.25 max\nfin de releve1\n3\nNE Error\n")

    def test_files_are_shared_with_the_basic_of_the_x07(self):
        # le fichier écrit par Basic07, relu par le BASIC de la ROM sur la même machine
        prog = build('''OPEN "data" FOR OUTPUT AS #1
WRITE #1, "ada", 36.5, 7
''')
        m = emu.prepare_binary(prog.mem, prog.entry, "", [], 16)
        m.run(30_000_000)
        out, _ = emu.run_basic('10 INIT#1,"RAM:DATA":INPUT#1,N$,V,K:PRINT N$;V;K\n',
                               machine=emu.power_on(emu.power_off(m), 16))
        self.assertIn("ada 36.5  7", out)

    def test_graphics_are_clipped(self):
        m = run('''LINE -10, 5, 200, 5
PSET 3, 30
PSET 3, 30, 0
BOX 10, 10, 13, 12, 1 FILL
CIRCLE 60, 16, 40
''')
        lcd = m.lcd
        self.assertTrue(all(lcd.get(x, 5) for x in range(120)))
        self.assertFalse(lcd.get(3, 30))
        self.assertTrue(all(lcd.get(x, y) for x in range(10, 14) for y in range(10, 13)))
        self.assertTrue(lcd.get(20, 16) or lcd.get(21, 16))     # cercle coupé : côté gauche

    def test_small_programs_stay_small(self):
        self.assertLess(build("PRINT 1\n").end, 0x3FF1)
        prog = build("PRINT 1\n")
        self.assertLess(prog.end + 1 - prog.entry, 1400)   # bibliothèque en petits modules

    def test_debugger_shows_basic_names_and_values(self):
        from x07asm.ide import Session
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, "v.b07")
            with open(path, "w", encoding="utf-8") as f:
                f.write('''DIM g AS REAL = 2.5, nom AS STRING * 10, t(2) AS INTEGER
FUNCTION scale(BYREF x AS REAL, k AS INTEGER, s AS STRING) AS REAL
  DIM y AS REAL
  y = x * k
  RETURN y + g
END FUNCTION
nom = "ada"
t(1) = 7
PRINT scale(g, 3, nom)
''')
            s = Session(path, 16)
            s.build()
            s.toggle_break(5)
            s.m.interactive = False
            self.assertEqual(s.run(), "point d'arrêt")
            text = "\n".join(s.variables())
        finally:
            shutil.rmtree(d)
        for want in ("g = 2.5", 'nom = "ada"', "t = {0, 7, 0}", "— scale —", "x = 2.5",
                     "y = 7.5", 's = "ada"'):
            self.assertIn(want, text)
        self.assertNotIn("bv_", text)
        self.assertNotIn("b07_", text)

    def test_examples_build(self):
        for f in sorted(os.listdir(os.path.join(ROOT, "exemples", "b07"))):
            if f.endswith(".b07"):
                prog = ccomp.build_c(os.path.join(ROOT, "exemples", "b07", f), "auto",
                                     top=0x3FF1, ram_top=0x3FFF)
                self.assertIn("main", prog.symbols, f)


if __name__ == "__main__":
    unittest.main()
