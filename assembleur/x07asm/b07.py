"""Basic07 (.b07) : le Basic89 de la TI-89, adapté au Canon X-07, traduit en C pour SDCC.

Un BASIC structuré dans l'esprit du QuickBASIC (blocs, SUB, FUNCTION, TYPE, BYREF /
BYVAL), le même langage que Basic89 (projet Ti89-ide) à l'écran et aux nombres près :

  - REAL : réel en double précision de la ROM du X-07 (14 chiffres, calcul décimal),
    au lieu du FIXED de la TI-89 ; les constantes (2.5, 1E-3) sont converties à la
    compilation par la routine FIN de la ROM ;
  - écran de 20 x 4 caractères, 120 x 32 points ; INKEY$ et GETKEY() au lieu de KEYDOWN ;
  - STRING : 80 caractères au plus par défaut (STRING * n : n, jusqu'à 255).

Chaque instruction produite est précédée d'une directive #line qui renvoie à la ligne
du .b07 : les messages de SDCC, les points d'arrêt et le pas à pas de l'IDE portent
sur le programme BASIC.  Le C produit est compilé comme un .c (ccomp.py).

Conventions du C produit : variables bv_nom, procédures bs_nom, types bt_Nom ; les
noms en b07_ appartiennent à la bibliothèque et aux temporaires.  Une expression
réelle est une expression C qui vaut l'adresse du résultat (const real *).
"""
import os
import re

__all__ = ["B07Error", "translate"]

STR_DEFAULT = 80            # STRING sans « * n »


class B07Error(Exception):
    def __init__(self, line, msg):
        super().__init__(msg)
        self.line = int(line)
        self.file = getattr(line, "file", None)     # lignes d'un fichier inclus
        self.msg = msg


class Loc(int):
    """Numéro de ligne qui connaît son fichier (programme ou fichier inclus)."""

    def __new__(cls, n, file):
        o = int.__new__(cls, n)
        o.file = file
        return o


# ------------------------------------------------------------------ analyse lexicale
_TOKEN_RE = re.compile(r"""
    (?P<ws>[ \t\r]+)
  | (?P<comment>'.*)
  | (?P<num>&[Hh][0-9A-Fa-f]+|&[Bb][01]+|(?:\d+\.?\d*|\.\d+)(?:[Ee][-+]?\d+)?)
  | (?P<str>"[^"\n]*"?)
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*\$?)
  | (?P<op>\+=|-=|\*=|/=|<>|<=|>=|[-+*/\\^=<>(),;:.#])
""", re.X)


class Tok:
    __slots__ = ("kind", "val", "line")

    def __init__(self, kind, val, line):
        self.kind, self.val, self.line = kind, val, line

    def is_(self, *words):
        return self.kind in ("id", "op") and self.val.upper() in words

    def __repr__(self):
        return f"{self.kind}:{self.val}"


def tokenize_line(text, line):
    toks, pos = [], 0
    while pos < len(text):
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise B07Error(line, f"caractère inattendu {text[pos]!r}")
        pos = m.end()
        kind, val = m.lastgroup, m.group()
        if kind in ("ws", "comment"):
            continue
        if kind == "id" and val.upper() == "REM":
            break
        if kind == "str":
            if not val.endswith('"') or len(val) < 2:
                raise B07Error(line, "guillemet fermant manquant")
            val = val[1:-1]
        toks.append(Tok(kind, val, line))
    return toks


KEYWORDS = set("""
AND AS BOX CALL CASE CIRCLE CLS CONST DIM DO ELSE ELSEIF END EXIT FILL FOR FUNCTION IF
LINE LOCATE LOOP MOD NEXT NOT OR PRINT PSET RETURN STEP SUB THEN TO UNTIL WAITKEY WEND
WHILE SELECT IS TYPE INPUT INCLUDE BYVAL BYREF BEEP OPEN CLOSE KILL WRITE FILESPACE
""".split())

TYPES = {"INTEGER": "int", "LONG": "long", "BOOLEAN": "bool", "REAL": "real",
         "STRING": "str"}
STR_FUNCS = {"LEFT$", "RIGHT$", "MID$", "STR$", "CHR$", "UCASE$", "LCASE$", "LEN", "ASC",
             "INSTR", "VAL", "INKEY$"}
NUM_FUNCS = {"ABS", "MIN", "MAX", "INT", "FIX", "ROUND", "SQR", "SIN", "COS", "TAN", "ATN",
             "EXP", "LOG"}
RESERVED = {"TRUE", "FALSE", "RND", "GETKEY", "PI", "UBOUND", "LBOUND", "EOF"}
FILE_MODES = {"INPUT": "F_READ", "OUTPUT": "F_WRITE", "APPEND": "F_APPEND"}

# mots de Basic89 sans équivalent sur le X-07 : message explicite
NOT_ON_X07 = {
    "FIXED": "le X-07 calcule en réels : DIM x AS REAL (14 chiffres)",
    "KEYDOWN": "le X-07 ne lit qu'une touche à la fois : k$ = INKEY$ (\"\" si aucune), "
               "ou GETKEY() qui l'attend",
    "SCREEN": "l'écran du X-07 n'a ni gris ni écran caché : on dessine directement",
    "FLIP": "l'écran du X-07 n'a pas d'écran caché : on dessine directement",
    "COLOR": "l'écran du X-07 est noir et blanc : PSET x, y, 0 efface un point",
    "WAITFRAME": "pas d'horloge rapide sur le X-07",
    "DELAY": "pas d'horloge rapide sur le X-07",
    "TICKS": "pas d'horloge rapide sur le X-07",
    "IMAGE": "pas de sprites sur le X-07 (dessin par commandes au second processeur)",
    "SPRITE": "pas de sprites sur le X-07 (dessin par commandes au second processeur)",
    "TILESET": "pas de sprites sur le X-07",
    "MAP": "pas de sprites sur le X-07",
    "MAPROW": "pas de sprites sur le X-07",
    "COLLIDE": "pas de sprites sur le X-07",
    "SOUND": "BEEP note, durée (note 1-4095, durée en 1/20 s)",
    "PLAY": "BEEP note, durée (note 1-4095, durée en 1/20 s)",
    "SAVE": "fichiers en RAM du X-07 : OPEN \"nom\" FOR OUTPUT AS #1, puis PRINT #1, ...",
    "LOAD": "fichiers en RAM du X-07 : OPEN \"nom\" FOR INPUT AS #1, puis INPUT #1, ...",
    "EXISTS": "ouvrez le fichier FOR APPEND (créé s'il n'existe pas), puis FOR INPUT",
    "ISIN": "SIN(x) calcule en réels (radians)",
    "ICOS": "COS(x) calcule en réels (radians)",
}

INT_TYPES = ("int", "long", "bool")
CMP = {"=": "==", "<>": "!=", "<": "<", ">": ">", "<=": "<=", ">=": ">="}
R_ARITH = {"+": "r_add", "-": "r_sub", "*": "r_mul", "/": "r_div", "^": "r_pow"}
R_FUNCS = {"SQR": "r_sqrt", "SIN": "r_sin", "COS": "r_cos", "TAN": "r_tan", "ATN": "r_atn",
           "EXP": "r_exp", "LOG": "r_log", "INT": "r_intp", "FIX": "r_fix",
           "ROUND": "b07_rround", "ABS": "r_abs"}


def is_rec(ty):
    return ty.startswith("rec:")


def basic_type(ty):
    return ty[4:] if is_rec(ty) else {"int": "INTEGER", "long": "LONG", "bool": "BOOLEAN",
                                      "real": "REAL", "str": "STRING"}.get(ty, ty)


def int_literal(code):
    """Valeur d'une constante entière écrite en C (12, (-3), 70000L), ou None."""
    m = re.fullmatch(r"\(?(-?\d+)L?\)?", code.replace(" ", ""))
    return int(m.group(1)) if m else None


class Var:
    """Variable, paramètre ou champ.  dims : bornes supérieures (tableaux)."""

    def __init__(self, name, ctype, dims=None, line=0, byref=False, cap=STR_DEFAULT):
        self.name, self.ctype, self.dims, self.line = name, ctype, dims, line
        self.byref = byref          # passé par adresse : (*bv_x)
        self.cap = cap              # STRING : longueur maximale
        self.readonly = False       # paramètre sans mot-clé (STRING, TYPE)
        self.sizes = None           # tableau en paramètre : noms C de ses tailles
        self.strsize = None         # tableau de STRING en paramètre, ou BYREF STRING :
                                    # nom C de la taille d'un élément (zéro compris)
        self.flat = False           # tableau en paramètre : pointeur sur le 1er élément

    def size_exprs(self):
        return self.sizes if self.sizes else [str(d + 1) for d in self.dims]

    def str_size(self):
        return self.strsize if self.strsize else str(self.cap + 1)

    @property
    def ref(self):
        return f"(*bv_{self.name})" if self.byref else f"bv_{self.name}"


class Record:
    def __init__(self, name, line, display):
        self.name, self.line, self.display = name, line, display
        self.fields = {}


class Param:
    """Paramètre.  mode : "val" (copie), "ro" (STRING ou TYPE sans mot-clé : lecture
    seule, sans copie), "copy" (BYVAL STRING : copie locale de cap caractères), "ref"
    (BYREF).  rank > 0 : tableau, toujours par adresse."""

    def __init__(self, name, ty, mode, rank=0, cap=STR_DEFAULT):
        self.name, self.ty, self.mode, self.rank, self.cap = name, ty, mode, rank, cap
        self.key = name.lower()


class Proc:
    def __init__(self, name, params, ret, line):
        self.name, self.params, self.ret, self.line = name, params, ret, line
        self.cname = name.lower().replace("$", "_S")


def c_string(s, line):
    out = []
    for ch in s:
        try:
            b = ch.encode("latin-1")[0]
        except UnicodeEncodeError:
            raise B07Error(line, f"caractère {ch!r} : le X-07 ne l'affiche pas")
        if ch in '"\\':
            out.append("\\" + ch)
        elif 32 <= b < 127:
            out.append(ch)
        else:
            out.append(f"\\{b:03o}")
    return "".join(out)


def real_bytes(text, line):
    """Les 8 octets BCD d'une constante, calculés par la routine FIN de la ROM."""
    from . import basic
    try:
        data, _ = basic.rom_constant(text + "#")
    except basic.CompileError as e:
        raise B07Error(line, str(e))
    return data


# ------------------------------------------------------------------ traducteur
class Compiler:
    def __init__(self, source, path):
        self.path = os.path.abspath(path).replace("\\", "/")
        self.filename = os.path.basename(path)
        self.base_dir = os.path.dirname(os.path.abspath(path))
        self.lines = source.split("\n")
        self.globals = {}
        self.consts = {}
        self.procs = {}
        self.records = {}
        self.reals = {}             # texte d'une constante -> nom C (b07_kN)
        self.proc = None
        self.locals = {}
        self.out = None
        self.blocks = []
        self.label_n = 0
        self.indent = 1
        self.tmp_n = self.rtmp_n = 0          # temporaires de l'instruction en cours
        self.tmp_max = self.rtmp_max = 0      # ... de la procédure (ou du programme)
        self.str_cap = STR_DEFAULT            # plus longue STRING du programme
        self.file_space = None                # FILESPACE n : zone des fichiers (FSET)

    @property
    def tmp_size(self):
        return self.str_cap + 1

    # ---------------------------------------------------------- sortie
    def line_file(self, line):
        f = getattr(line, "file", None)
        return self.path if f in (None, self.filename) else \
            os.path.join(self.base_dir, f).replace("\\", "/")

    def emit(self, line, text):
        self.out.append(f'#line {int(line)} "{self.line_file(line)}"')
        self.out.append("  " * self.indent + text)

    def emit_raw(self, text):
        self.out.append("  " * self.indent + text)

    def new_label(self):
        self.label_n += 1
        return self.label_n

    def real_const(self, text, line):
        """Adresse d'une constante réelle (convertie une fois, à la compilation)."""
        key = text.upper().lstrip("+")
        if key not in self.reals:
            self.reals[key] = (f"b07_k{len(self.reals) + 1}", real_bytes(key, line))
        return f"&{self.reals[key][0]}"

    # ---------------------------------------------------------- noms
    def ctype(self, ty):
        if ty == "str":
            return "const char *"
        if ty == "bool":
            return "int"
        return f"bt_{self.records[ty[4:]].display}" if is_rec(ty) else ty

    def tname(self, ty):
        return self.records[ty[4:]].display if is_rec(ty) else basic_type(ty)

    def lookup(self, name, line):
        key = name.lower()
        if self.proc and key in self.locals:
            return self.locals[key]
        if key in self.globals:
            return self.globals[key]
        if key in self.consts:
            raise B07Error(line, f"'{name}' est une CONST, pas une variable : on ne peut ni la "
                                 "changer ni la passer BYREF (copiez-la dans une variable)")
        up = name.upper()
        if up in NOT_ON_X07:
            raise B07Error(line, f"{up} : {NOT_ON_X07[up]}")
        raise B07Error(line, f"variable '{name}' non déclarée (DIM {name} AS INTEGER)")

    def check_new_name(self, name, line, where):
        up = name.upper()
        if name.endswith("$"):
            raise B07Error(line, f"'{name}' : le $ est réservé aux fonctions de texte (LEFT$...) ; "
                                 "déclarez un texte par DIM nom AS STRING")
        if up in KEYWORDS or up in TYPES or up in STR_FUNCS or up in NUM_FUNCS or \
                up in RESERVED or up in NOT_ON_X07:
            raise B07Error(line, f"'{name}' est un mot réservé")
        key = name.lower()
        if key in where or key in self.consts or (key in self.procs and where is not None):
            raise B07Error(line, f"'{name}' est déjà déclaré")

    # ---------------------------------------------------------- lecture
    def read_lines(self, rel, lines, toklines, seen):
        for i, text in enumerate(lines, 1):
            loc = Loc(i, rel)
            t = tokenize_line(text, loc)
            if not t:
                continue
            if t[0].is_("INCLUDE"):
                if len(t) != 2 or t[1].kind != "str":
                    raise B07Error(loc, 'INCLUDE "fichier.b07" attendu')
                target = os.path.normpath(os.path.join(os.path.dirname(rel), t[1].val))
                if target.replace("\\", "/").startswith("../") or os.path.isabs(t[1].val):
                    target = t[1].val
                full = os.path.join(self.base_dir, target)
                key = os.path.normcase(os.path.abspath(full))
                if key in seen:
                    continue
                seen.add(key)
                try:
                    with open(full, encoding="utf-8") as f:
                        sub = f.read().split("\n")
                except FileNotFoundError:
                    raise B07Error(loc, f"fichier introuvable : {t[1].val} (chemin relatif au "
                                        "fichier qui l'inclut)")
                except (OSError, UnicodeDecodeError) as e:
                    raise B07Error(loc, f"lecture impossible de {t[1].val} ({e.__class__.__name__})")
                self.read_lines(target.replace("\\", "/"), sub, toklines, seen)
                continue
            toklines.append(t)

    def compile(self):
        toklines = []
        main_key = os.path.normcase(os.path.join(self.base_dir, self.filename))
        self.read_lines(self.filename, self.lines, toklines, {main_key})
        toklines = self.prescan(toklines)
        main = []
        self.out = main
        procs_code = []
        for toks in toklines:
            self.statement_line(toks, procs_code)
        if self.proc:
            raise B07Error(self.proc.line, f"SUB/FUNCTION {self.proc.name} sans END")
        if self.blocks:
            kind, line = self.blocks[-1][0], self.blocks[-1][1]
            raise B07Error(line, f"{kind} sans sa fin ({self.block_end(kind)})")
        return self.assemble(main, procs_code)

    def block_end(self, kind):
        return {"IF": "END IF", "FOR": "NEXT", "DO": "LOOP", "WHILE": "WEND",
                "SELECT": "END SELECT"}[kind]

    def prescan(self, toklines):
        """Lit les TYPE (retirés des lignes à traduire), puis enregistre les SUB et
        FUNCTION, que l'on peut appeler avant leur définition."""
        rest, rec = [], None
        for toks in toklines:
            line = toks[0].line
            if rec is not None:
                if toks[0].is_("END") and len(toks) > 1 and toks[1].is_("TYPE"):
                    Parser(self, toks, 2).end()
                    if not rec.fields:
                        raise B07Error(rec.line, f"TYPE {rec.display} sans champ")
                    rec = None
                    continue
                p = Parser(self, toks, 0)
                f = p.expect_id()
                self.check_new_name(f.val, line, rec.fields)
                dims = p.dims()
                p.expect_word("AS")
                ty = p.type_name()
                if ty == f"rec:{rec.name}":
                    raise B07Error(line, "un TYPE ne peut pas se contenir lui-même")
                p.end()
                rec.fields[f.val.lower()] = Var(f.val.lower(), ty, dims, line, cap=p.cap)
                continue
            if toks[0].is_("TYPE"):
                if len(toks) != 2 or toks[1].kind != "id":
                    raise B07Error(line, "TYPE nom attendu")
                name = toks[1].val
                self.check_new_name(name, line, self.records)
                rec = Record(name.lower(), line, name)
                self.records[rec.name] = rec
                continue
            rest.append(toks)
        if rec is not None:
            raise B07Error(rec.line, f"TYPE {rec.display} sans END TYPE")
        for toks in rest:
            if toks[0].is_("SUB", "FUNCTION") and len(toks) > 1:
                p = Parser(self, toks, 1)
                name_tok = p.expect_id()
                self.check_new_name(name_tok.val.rstrip("$"), name_tok.line, self.procs)
                params = p.params()
                ret = None
                if toks[0].is_("FUNCTION"):
                    p.expect_word("AS")
                    ret = p.type_name()
                    if name_tok.val.endswith("$") and ret != "str":
                        raise B07Error(toks[0].line, f"{name_tok.val} : un nom finissant par $ "
                                                     "est pour une FUNCTION ... AS STRING")
                    if is_rec(ret):
                        raise B07Error(toks[0].line, "une FUNCTION ne peut pas rendre un TYPE "
                                                     "(passez-le BYREF à une SUB)")
                p.end()
                if toks[0].is_("SUB") and name_tok.val.endswith("$"):
                    raise B07Error(toks[0].line, "un nom de SUB ne finit pas par $")
                self.procs[name_tok.val.lower()] = Proc(name_tok.val, params, ret, toks[0].line)
        return rest

    def assemble(self, main, procs_code):
        lines = [f"/* Produit par Basic07 depuis {self.filename} : ne pas modifier, "
                 "modifier le .b07 */",
                 '#include "b07rt.h"', ""]
        for name, data in self.reals.values():
            lines.append(f"static const real {name} = {{{{{', '.join('0x%02X' % b for b in data)}}}}};")
        for r in self.records.values():
            lines.append("typedef struct {")
            for f in r.fields.values():
                lines.append(f"  {self.decl(f)};")
            lines.append(f"}} bt_{r.display};")
        for p in self.procs.values():
            lines.append(self.proc_header(p) + ";")
        for v in self.globals.values():
            lines.append(f"static {self.decl(v)};")
        for k in range(self.tmp_max):
            lines.append(f"static char b07_t{k}[{self.tmp_size}];")
        for k in range(self.rtmp_max):
            lines.append(f"static real b07_r{k};")
        if self.file_space is not None:
            lines.append(f"const unsigned int x07_fspace = {self.file_space};")
        lines.append("")
        lines += [ln.replace("@TMP@", str(self.tmp_size)) for ln in procs_code]
        lines += ["int main(void)", "{"]
        lines += [ln.replace("@TMP@", str(self.tmp_size)) for ln in main]
        lines.append("#line RESET")
        lines += ["  return 0;", "}", ""]
        cname = os.path.splitext(self.path)[0] + "_b07.c"
        final = []
        for ln in lines:
            if ln == "#line RESET":
                ln = f'#line {len(final) + 2} "{cname}"'
            final.append(ln)
        return "\n".join(final)

    def decl(self, v):
        dims = "".join(f"[{d + 1}]" for d in v.dims or ())
        if v.ctype == "str":
            return f"char bv_{v.name}{dims}[{v.cap + 1}]"
        return f"{self.ctype(v.ctype)} bv_{v.name}{dims}"

    def elem_ctype(self, ty):
        return "char" if ty == "str" else self.ctype(ty)

    def param_c(self, pa):
        n, ty = pa.key, pa.ty
        if pa.rank:                 # adresse du premier élément, puis les tailles
            out = [f"{self.elem_ctype(ty)} *bv_{n}"]
            out += [f"int b07_d{k}_{n}" for k in range(1, pa.rank + 1)]
            if ty == "str":
                out.append(f"int b07_s_{n}")
            return ", ".join(out)
        if pa.mode == "ref":
            if ty == "str":
                return f"char *bv_{n}, int b07_s_{n}"
            return f"{self.ctype(ty)} *bv_{n}"
        if pa.mode == "copy":
            return f"const char *b07_in_{n}"
        if pa.mode == "ro":
            return f"const char *bv_{n}" if ty == "str" else f"const {self.ctype(ty)} *bv_{n}"
        if ty == "real" or is_rec(ty):       # copie faite à l'entrée (SDCC ne passe pas
            return f"const {self.ctype(ty)} *b07_in_{n}"     # de structure)
        return f"{self.ctype(ty)} bv_{n}"

    def proc_header(self, p):
        args = [self.param_c(pa) for pa in p.params]
        if p.ret == "real":
            args.insert(0, "real *b07_ret")
        ret = "const char *" if p.ret == "str" else "void" if p.ret in (None, "real") \
            else self.ctype(p.ret)
        return f"static {ret}{'' if ret.endswith('*') else ' '}bs_{p.cname}({', '.join(args) or 'void'})"

    # ---------------------------------------------------------- instructions
    def statement_line(self, toks, procs_code):
        i = 0
        while i < len(toks):
            if toks[i].is_("IF"):
                then = next((k for k in range(i, len(toks)) if toks[k].is_("THEN")), None)
                if then is not None and then + 1 < len(toks) and not toks[then + 1].is_(":"):
                    self.single_line_if(toks[i:], procs_code)
                    return
            j = i
            while j < len(toks) and not toks[j].is_(":"):
                j += 1
            if j > i:
                self.statement(toks[i:j], procs_code)
            i = j + 1

    def single_line_if(self, toks, procs_code):
        self.tmp_n = self.rtmp_n = 0
        p = Parser(self, toks, 1)
        cond = p.condition()
        p.expect_word("THEN")
        rest = toks[p.i:]
        else_at = next((k for k, t in enumerate(rest) if t.is_("ELSE")), None)
        self.emit(toks[0].line, f"if ({cond}) {{")
        self.indent += 1
        self.statement_line(rest if else_at is None else rest[:else_at], procs_code)
        self.indent -= 1
        if else_at is not None:
            self.emit_raw("} else {")
            self.indent += 1
            self.statement_line(rest[else_at + 1:], procs_code)
            self.indent -= 1
        self.emit_raw("}")

    def ret_stmt(self):
        if self.proc.ret in (None, "real"):
            return "return;"
        return 'return "";' if self.proc.ret == "str" else "return 0;"

    def statement(self, toks, procs_code):
        t0 = toks[0]
        line = t0.line
        word = t0.val.upper() if t0.kind == "id" else None
        p = Parser(self, toks, 1)
        self.tmp_n = self.rtmp_n = 0

        if self.blocks and self.blocks[-1][0] == "SELECT" and self.blocks[-1][4] == 0 \
                and word != "CASE" and not (word == "END" and len(toks) > 1 and toks[1].is_("SELECT")):
            raise B07Error(line, "CASE attendu après SELECT CASE")

        if word in ("SUB", "FUNCTION"):
            if self.proc:
                raise B07Error(line, "pas de SUB ni de FUNCTION l'une dans l'autre")
            if self.blocks:
                raise B07Error(line, f"{word} dans un bloc {self.blocks[-1][0]}")
            self.proc = self.procs[toks[1].val.lower()]
            self.locals = {}
            self.pro_decl, self.pro_code = [], []
            for pa in self.proc.params:
                v = Var(pa.key, pa.ty, byref=(pa.mode == "ref" and pa.ty != "str" and not pa.rank)
                        or (pa.mode == "ro" and is_rec(pa.ty)), cap=pa.cap)
                if pa.rank:
                    v.dims = [None] * pa.rank
                    v.flat = True
                    v.sizes = [f"b07_d{k}_{pa.key}" for k in range(1, pa.rank + 1)]
                    v.strsize = f"b07_s_{pa.key}" if pa.ty == "str" else None
                elif pa.mode == "ref" and pa.ty == "str":
                    v.strsize = f"b07_s_{pa.key}"
                elif pa.mode == "ro":
                    v.readonly = True
                elif pa.mode == "copy":     # BYVAL STRING : copie locale
                    self.pro_decl.append(f"  char bv_{pa.key}[{pa.cap + 1}];")
                    self.pro_code.append(f"  b07_sset(bv_{pa.key}, {pa.cap + 1}, b07_in_{pa.key});")
                elif pa.mode == "val" and (pa.ty == "real" or is_rec(pa.ty)):   # copie locale
                    self.pro_decl.append(f"  {self.ctype(pa.ty)} bv_{pa.key};")
                    self.pro_code.append(f"  bv_{pa.key} = *b07_in_{pa.key};")
                self.locals[pa.key] = v
            self.saved_tmp = (self.tmp_max, self.rtmp_max)
            self.tmp_max = self.rtmp_max = 0
            self.saved_out, self.out = self.out, []
            self.proc_line = line
            self.indent = 1
            return
        if word == "END" and len(toks) > 1 and toks[1].is_("SUB", "FUNCTION"):
            kind = toks[1].val.upper()
            if not self.proc or (kind == "SUB") != (self.proc.ret is None):
                raise B07Error(line, f"END {kind} sans {kind}")
            if self.blocks:
                b = self.blocks[-1]
                raise B07Error(b[1], f"{b[0]} sans sa fin ({self.block_end(b[0])})")
            body = self.out
            code = [f'#line {int(self.proc_line)} "{self.line_file(self.proc_line)}"',
                    self.proc_header(self.proc), "{"]
            for v in self.locals.values():
                if v.name not in {pa.key for pa in self.proc.params}:
                    code.append(f"  {self.decl(v)};")
            code += self.pro_decl
            for k in range(self.tmp_max):
                code.append(f"  char b07_t{k}[@TMP@];")
            for k in range(self.rtmp_max):
                code.append(f"  real b07_r{k};")
            if self.proc.ret == "str":
                code.append("  static char b07_rs[@TMP@];     /* la STRING rendue */")
            code += self.pro_code
            self.tmp_max, self.rtmp_max = self.saved_tmp
            last = body[-1] if body else ""
            ends = re.match(r"  \S", last) and re.search(r"(^|; )return\b[^;]*;$", last.strip())
            code += body
            self.out = code
            if ends:
                pass                        # RETURN en dernier : rien à ajouter
            elif self.proc.ret == "real":
                self.emit(line, "r_int(b07_ret, 0);")
            elif self.proc.ret:
                self.emit(line, self.ret_stmt())
            self.out.append("}")
            self.out.append("#line RESET")
            procs_code += self.out
            self.out = self.saved_out
            self.proc = None
            self.locals = {}
            return

        if word == "DIM":
            self.dim(p, line)
        elif word == "CONST":
            while True:
                name = p.expect_id()
                self.check_new_name(name.val, line, self.consts)
                if self.known(name.val):
                    raise B07Error(line, f"'{name.val}' est déjà une variable")
                p.expect_op("=")
                self.consts[name.val.lower()] = p.const_value()
                if not p.more():
                    break
                p.expect_op(",")
        elif word == "IF":
            cond = p.condition()
            p.expect_word("THEN")
            p.end()
            self.emit(line, f"if ({cond}) {{")
            self.blocks.append(["IF", line, False])
            self.indent += 1
        elif word == "ELSEIF":
            b = self.need_block("IF", line, "ELSEIF")
            if b[2]:
                raise B07Error(line, "ELSEIF après ELSE")
            cond = p.condition()
            p.expect_word("THEN")
            p.end()
            self.indent -= 1
            self.emit(line, f"}} else if ({cond}) {{")
            self.indent += 1
        elif word == "ELSE":
            b = self.need_block("IF", line, "ELSE")
            if b[2]:
                raise B07Error(line, "deux ELSE dans le même IF")
            b[2] = True
            p.end()
            self.indent -= 1
            self.emit_raw("} else {")
            self.indent += 1
        elif word == "SELECT":
            p.expect_word("CASE")
            e, sty = p.expr()
            if sty != "str":
                p.num(sty)
            p.end()
            n = self.new_label()
            self.emit(line, "{")
            self.indent += 1
            if sty == "str":
                self.emit(line, f"char b07_s{n}[@TMP@]; b07_sset(b07_s{n}, @TMP@, {e});")
                var = f"b07_s{n}"
            elif sty == "real":
                self.emit(line, f"real b07_s{n}; b07_s{n} = *{e};")
                var = f"&b07_s{n}"
            else:
                self.emit(line, f"long b07_s{n}; b07_s{n} = {e};")
                sty, var = "long", f"b07_s{n}"
            # [genre, ligne, CASE ELSE vu, numéro, nombre de CASE, type, valeur]
            self.blocks.append(["SELECT", line, False, n, 0, sty, var])
        elif word == "CASE":
            b = self.need_block("SELECT", line, "CASE")
            if b[2]:
                raise B07Error(line, "CASE après CASE ELSE")
            if p.more() and p.peek().is_("ELSE"):
                p.next()
                p.end()
                b[2] = True
                if b[4] == 0:
                    self.emit(line, "{")
                    self.indent += 1
                else:
                    self.indent -= 1
                    self.emit(line, "} else {")
                    self.indent += 1
                b[4] += 1
                return
            cond = p.case_tests(b[6], b[5])
            if b[4] == 0:
                self.emit(line, f"if ({cond}) {{")
                self.indent += 1
            else:
                self.indent -= 1
                self.emit(line, f"}} else if ({cond}) {{")
                self.indent += 1
            b[4] += 1
        elif word == "END" and len(toks) > 1 and toks[1].is_("SELECT"):
            b = self.need_block("SELECT", line, "END SELECT")
            p.next()
            p.end()
            self.blocks.pop()
            if b[4]:
                self.indent -= 1
                self.emit_raw("}")
            self.indent -= 1
            self.emit_raw("}")
        elif word == "END" and len(toks) > 1 and toks[1].is_("IF"):
            self.need_block("IF", line, "END IF")
            self.blocks.pop()
            self.indent -= 1
            self.emit_raw("}")
        elif word == "END":
            p.end()
            self.emit(line, "exit(0);")
        elif word == "FOR":
            self.for_stmt(p, line)
        elif word == "NEXT":
            b = self.need_block("FOR", line, "NEXT")
            if p.more():
                v = p.expect_id()
                if v.val.lower() != b[3]:
                    raise B07Error(line, f"NEXT {v.val} ne correspond pas à FOR {b[3]}")
            p.end()
            self.blocks.pop()
            self.emit(line, f"{b[6]} += {b[4]};")
            self.indent -= 1
            self.emit_raw("}")
            self.close_label(b)
            self.indent -= 1
            self.emit_raw("}")
        elif word == "DO":
            n = self.new_label()
            if p.more():
                kw = p.expect_word("WHILE", "UNTIL")
                cond = p.condition()
                c = cond if kw == "WHILE" else f"!({cond})"
                self.emit(line, f"while ({c}) {{")
            else:
                self.emit(line, "for (;;) {")
            p.end()
            self.blocks.append(["DO", line, False, n])
            self.indent += 1
        elif word == "LOOP":
            b = self.need_block("DO", line, "LOOP")
            if p.more():
                kw = p.expect_word("WHILE", "UNTIL")
                cond = p.condition()
                p.end()
                b[2] = True
                self.emit(line, f"if (!({cond})) goto b07_x{b[3]};" if kw == "WHILE"
                          else f"if ({cond}) goto b07_x{b[3]};")
            self.blocks.pop()
            self.indent -= 1
            self.emit_raw("}")
            self.close_label(b)
        elif word == "WHILE":
            cond = p.condition()
            p.end()
            self.emit(line, f"while ({cond}) {{")
            self.blocks.append(["WHILE", line, False, self.new_label()])
            self.indent += 1
        elif word == "WEND":
            b = self.need_block("WHILE", line, "WEND")
            p.end()
            self.blocks.pop()
            self.indent -= 1
            self.emit_raw("}")
            self.close_label(b)
        elif word == "EXIT":
            what = p.expect_word("FOR", "DO", "WHILE", "SUB", "FUNCTION")
            p.end()
            if what in ("SUB", "FUNCTION"):
                if not self.proc or (what == "SUB") != (self.proc.ret is None):
                    raise B07Error(line, f"EXIT {what} hors d'une {what}")
                if self.proc.ret == "real":
                    self.emit(line, "r_int(b07_ret, 0); return;")
                else:
                    self.emit(line, self.ret_stmt())
            else:
                b = next((b for b in reversed(self.blocks) if b[0] == what), None)
                if b is None:
                    raise B07Error(line, f"EXIT {what} hors d'une boucle {what}")
                b[2] = True
                self.emit(line, f"goto b07_x{b[3] if what != 'FOR' else b[5]};")
        elif word == "RETURN":
            if not self.proc or self.proc.ret is None:
                raise B07Error(line, "RETURN valeur : seulement dans une FUNCTION")
            e, ety = p.expr()
            p.end()
            p.same_kind(self.proc.ret, ety, "RETURN")
            if ety == "str":
                self.emit(line, f"return b07_sset(b07_rs, sizeof b07_rs, {e});")
            elif self.proc.ret == "real":
                self.emit(line, f"*b07_ret = *{p.conv(e, ety, 'real')}; return;")
            else:
                self.emit(line, f"return {p.conv(e, ety, self.proc.ret)};")
        elif word == "PRINT" and p.more() and p.peek().is_("#"):
            self.fprint_stmt(p, line, write=False)
        elif word == "WRITE":
            if not (p.more() and p.peek().is_("#")):
                raise B07Error(line, "WRITE #canal, valeur, ... (PRINT pour l'écran)")
            self.fprint_stmt(p, line, write=True)
        elif word == "PRINT":
            self.print_stmt(p, line)
        elif word == "INPUT" and p.more() and p.peek().is_("#"):
            self.finput_stmt(p, line)
        elif word == "LINE" and p.more() and p.peek().is_("INPUT"):
            p.next()
            ch = p.channel()
            p.expect_op(",")
            name = p.expect_id()
            target, ty = p.lvalue(name)
            size = p.ssize
            p.end()
            p.writable(name)
            if ty != "str":
                raise B07Error(line, "LINE INPUT # lit une ligne dans une STRING")
            self.emit(line, f"if (f_gets({ch}, {target}, {size}) < 0) x07_raise(22);")
        elif word == "OPEN":
            name, nty = p.expr()
            p.same_kind("str", nty, "OPEN")
            p.expect_word("FOR")
            mode = p.expect_word(*FILE_MODES)
            p.expect_word("AS")
            ch = p.channel()
            size = "0"
            if p.more():
                if p.expect_word("SIZE", "LEN") and p.more() and p.peek().is_("="):
                    p.next()
                size = p.conv(*p.num_expr(), "int")
            p.end()
            self.emit(line, f"f_open({ch}, {name}, {FILE_MODES[mode]}, {size});")
        elif word == "CLOSE":
            while p.more():                   # le X-07 ne ferme pas ses fichiers
                p.channel()
                if p.more():
                    p.expect_op(",")
            self.emit(line, ";")
        elif word == "KILL":
            name, nty = p.expr()
            p.end()
            p.same_kind("str", nty, "KILL")
            self.emit(line, f"f_delete({name});")
        elif word == "FILESPACE":
            if self.proc or self.blocks:
                raise B07Error(line, "FILESPACE se place en tête du programme")
            n = p.const_expr()
            p.end()
            if not 64 <= n <= 20000:
                raise B07Error(line, "FILESPACE n : de 64 à 20000 octets")
            self.file_space = n
        elif word == "INPUT":
            if p.more() and p.peek().kind == "str":
                prompt = c_string(p.next().val, line)
                p.expect_op(";") if p.peek().is_(";") else p.expect_op(",")
                self.emit(line, f'x07_puts("{prompt}");')
            name = p.expect_id()
            target, ty = p.lvalue(name)
            p.end()
            p.writable(name)
            if ty == "str":
                self.emit(line, f"input({target}, {p.ssize});")
            elif ty == "real":
                self.emit(line, f"b07_inr(&{target});")
            else:
                p.num(ty)
                self.emit(line, f"{target} = b07_inl();")
        elif word == "CLS":
            p.end()
            self.emit(line, "cls();")
        elif word == "LOCATE":
            r, c = p.args(2)
            self.emit(line, f"b07_locate({r}, {c});")
        elif word == "PSET":
            a = p.args(2, 3)
            self.emit(line, f"b07_pset({a[0]}, {a[1]}, {a[2] if len(a) > 2 else 1});")
        elif word == "LINE":
            a = p.args(4, 5)
            self.emit(line, f"b07_line({', '.join(a[:4])}, {a[4] if len(a) > 4 else 1});")
        elif word == "BOX":
            a = p.args(4, 5, stop_word="FILL")
            fill = 1 if p.more() and p.expect_word("FILL") else 0
            p.end()
            self.emit(line, f"b07_box({', '.join(a[:4])}, {a[4] if len(a) > 4 else 1}, {fill});")
        elif word == "CIRCLE":
            a = p.args(3, 4)
            self.emit(line, f"b07_circle({', '.join(a[:3])}, {a[3] if len(a) > 3 else 1});")
        elif word == "BEEP":
            a = p.args(0, 2)
            if len(a) == 1:
                raise B07Error(line, "BEEP, ou BEEP note, durée (note 1-4095, durée en 1/20 s)")
            self.emit(line, f"beep({a[0]}, {a[1]});" if a else "beep(437, 2);")
        elif word == "WAITKEY":
            p.end()
            self.emit(line, "getkey();")
        elif word == "CALL":
            name = p.expect_id()
            self.call_stmt(name, p, line)
        elif word in NOT_ON_X07 and not (t0.val.lower() in self.procs or self.known(t0.val)):
            raise B07Error(line, f"{word} : {NOT_ON_X07[word]}")
        elif t0.kind == "id" and word not in KEYWORDS:
            if t0.val.lower() in self.procs and not (p.more() and p.peek().is_("=", "+=", "-=", "*=", "/=")):
                self.call_stmt(t0, p, line)
            else:
                self.assignment(t0, p, line)
        else:
            raise B07Error(line, f"'{t0.val}' inattendu")

    def known(self, name):
        key = name.lower()
        return key in self.globals or (self.proc is not None and key in self.locals)

    def need_block(self, kind, line, what):
        if not self.blocks or self.blocks[-1][0] != kind:
            if self.blocks:
                b = self.blocks[-1]
                raise B07Error(line, f"{what} trouvé, mais le {b[0]} de la ligne {b[1]} "
                                     f"n'est pas fermé ({self.block_end(b[0])})")
            raise B07Error(line, f"{what} sans {kind}")
        return self.blocks[-1]

    def close_label(self, b):
        if b[2]:
            n = b[5] if b[0] == "FOR" else b[3]
            self.emit_raw(f"b07_x{n}: ;")

    def dim(self, p, line):
        scope = self.locals if self.proc else self.globals
        while True:
            name = p.expect_id()
            self.check_new_name(name.val, line, scope)
            dims = p.dims()
            p.expect_word("AS")
            ctype = p.type_name()
            v = Var(name.val.lower(), ctype, dims, line, cap=p.cap)
            scope[v.name] = v
            if p.more() and p.peek().is_("="):
                if dims or is_rec(ctype):
                    raise B07Error(line, "un tableau ou un TYPE ne s'initialise pas par =")
                p.next()
                e, ety = p.expr()
                p.same_kind(ctype, ety, "DIM")
                if ctype == "str":
                    self.emit(line, f"b07_sset(bv_{v.name}, sizeof bv_{v.name}, {e});")
                elif ctype == "real":
                    self.emit(line, f"bv_{v.name} = *{p.conv(e, ety, 'real')};")
                else:
                    self.emit(line, f"bv_{v.name} = {p.conv(e, ety, ctype)};")
            elif dims or is_rec(ctype) or ctype == "real":   # DIM met à 0
                self.emit(line, f"memset(&bv_{v.name}, 0, sizeof bv_{v.name});")
            elif ctype == "str":
                self.emit(line, f"bv_{v.name}[0] = 0;")
            else:
                self.emit(line, f"bv_{v.name} = 0;")
            if not p.more():
                break
            p.expect_op(",")

    def for_stmt(self, p, line):
        var_tok = p.expect_id()
        ref, ty = p.lvalue(var_tok)
        p.writable(var_tok)
        if ty not in ("int", "long"):
            raise B07Error(line, "le compteur d'un FOR est un INTEGER ou un LONG")
        p.expect_op("=")
        start = p.conv(*p.num_expr(), ty)
        p.expect_word("TO")
        end = p.conv(*p.num_expr(), ty)
        step = "1"
        if p.more():
            p.expect_word("STEP")
            step = p.conv(*p.num_expr(), ty)
        p.end()
        n = self.new_label()
        self.emit(line, "{")
        self.indent += 1
        lit = int_literal(step)
        if lit is not None:
            st = step
            test = f"{ref} >= b07_to{n}" if lit < 0 else f"{ref} <= b07_to{n}"
            self.emit(line, f"long b07_to{n}; b07_to{n} = {end};")
        else:
            st = f"b07_st{n}"
            self.emit(line, f"long b07_to{n}, b07_st{n}; b07_to{n} = {end}; b07_st{n} = {step};")
            test = f"(b07_st{n} >= 0 ? {ref} <= b07_to{n} : {ref} >= b07_to{n})"
        self.emit(line, f"for ({ref} = {start}; {test}; ) {{")
        self.indent += 1
        # [genre, ligne, sortie utilisée, compteur, pas, numéro de sortie, compteur en C]
        self.blocks.append(["FOR", line, False, var_tok.val.lower(), st, n, ref])

    def fprint_stmt(self, p, line, write):
        """PRINT #c, a; b (comme à l'écran) ; WRITE #c, a, b : valeurs séparées
        par des virgules, relues une par une par INPUT #."""
        ch = p.channel()
        calls, newline = [], True
        if p.more():
            p.expect_op(",")
        first = True
        while p.more():
            t = p.peek()
            if t.is_(";", ","):
                p.next()
                if write and t.is_(";"):
                    raise B07Error(line, "WRITE # sépare les valeurs par des virgules")
                if not write:
                    calls.append(f"f_putc({ch}, ' ');" if t.is_(",") else "")
                newline = write
                continue
            newline = True
            if write and not first:
                calls.append(f"f_putc({ch}, ',');")
            first = False
            e, ty = p.expr()
            if ty == "str":
                calls.append(f"f_puts({ch}, {e});")
            elif ty == "real":
                calls.append(f"b07_fpr({ch}, {e});")
            else:
                p.num(ty)
                calls.append(f"b07_fpl({ch}, {e});")
        if newline:
            calls.append(f"f_putc({ch}, '\\n');")
        self.emit(line, " ".join(c for c in calls if c) or ";")

    def finput_stmt(self, p, line):
        """INPUT #c, a, b$ : valeurs suivantes du fichier (séparées par des espaces,
        des virgules, des points-virgules ou des fins de ligne), comme sur le X-07."""
        ch = p.channel()
        calls = []
        while True:
            p.expect_op(",")
            name = p.expect_id()
            target, ty = p.lvalue(name)
            p.writable(name)
            if ty == "str":
                calls.append(f"b07_sset({target}, {p.ssize}, f_tok({ch}));")
            elif ty == "real":
                calls.append(f"b07_val(&{target}, f_tok({ch}));")
            else:
                p.num(ty)
                calls.append(f"{target} = b07_atol(f_tok({ch}));")
            if not p.more():
                break
        self.emit(line, " ".join(calls))

    def print_stmt(self, p, line):
        calls, newline = [], True
        while p.more():
            t = p.peek()
            if t.is_(";"):
                p.next()
                newline = False
                continue
            if t.is_(","):
                p.next()
                calls.append("x07_putc(' ');")
                newline = False
                continue
            newline = True
            e, ty = p.expr()
            if ty == "str":
                calls.append(f"x07_puts({e});")
            elif ty == "real":
                calls.append(f"b07_pr({e});")
            else:
                p.num(ty)
                calls.append(f"b07_pl({e});")
        if newline:
            calls.append("putchar('\\n');")
        self.emit(line, " ".join(calls))

    def call_stmt(self, name_tok, p, line):
        proc = self.procs.get(name_tok.val.lower())
        if proc is None:
            raise B07Error(line, f"SUB '{name_tok.val}' inconnue")
        if proc.ret is not None:
            raise B07Error(line, f"{proc.name} est une FUNCTION : servez-vous de sa valeur, "
                                 f"par exemple x = {proc.name}(...)")
        paren = p.more() and p.peek().is_("(")
        if paren:
            p.next()
        args = p.call_arguments(proc, ")" if paren else None)
        if paren:
            p.expect_op(")")
        p.end()
        self.emit(line, f"bs_{proc.cname}({p.call_args(proc, args)});")

    def assignment(self, name_tok, p, line):
        if name_tok.val.lower() in self.consts:
            raise B07Error(line, f"'{name_tok.val}' est une CONST : elle ne change pas")
        target, ty = p.lvalue(name_tok)
        size = p.ssize
        p.writable(name_tok)
        if not p.more():
            raise B07Error(line, f"'{name_tok.val}' seul n'est pas une instruction "
                                 "(= valeur attendu, ou un nom de SUB)")
        op = p.next()
        if not op.is_("=", "+=", "-=", "*=", "/="):
            raise B07Error(line, f"= attendu après {name_tok.val}")
        e, ety = p.expr()
        p.end()
        if ty == "str" or ety == "str":
            p.same_kind(ty, ety, "=")
            if op.val not in ("=", "+="):
                raise B07Error(line, f"{op.val} ne s'emploie pas avec une STRING (= ou +=)")
            fn = "b07_sset" if op.val == "=" else "b07_sappend"
            self.emit(line, f"{fn}({target}, {size}, {e});")
        elif is_rec(ty) or is_rec(ety):
            if op.val != "=" or ty != ety:
                raise B07Error(line, f"on ne range pas un {self.tname(ety)} dans un {self.tname(ty)}")
            self.emit(line, f"{target} = {e};")
        elif ty == "real":
            if op.val != "=":
                e, ety = p.arith(p.address(target), "real", op.val[0], e, ety)
            self.emit(line, f"{target} = *{p.conv(e, ety, 'real')};")
        elif op.val == "=":
            self.emit(line, f"{target} = {p.conv(e, ety, ty)};")
        else:
            r, rty = p.arith(target, ty, op.val[0], e, ety)
            self.emit(line, f"{target} = {p.conv(r, rty, ty)};")


class Parser:
    """Analyse des expressions et des arguments d'une instruction."""

    def __init__(self, comp, toks, start):
        self.c, self.toks, self.i = comp, toks, start
        self.cap = STR_DEFAULT
        self.line = toks[0].line
        self.ssize = None           # taille (C) de la STRING du dernier lvalue
        self.whole = None

    def more(self):
        return self.i < len(self.toks)

    def peek(self):
        return self.toks[self.i]

    def next(self):
        if not self.more():
            raise B07Error(self.line, "instruction incomplète")
        t = self.toks[self.i]
        self.i += 1
        return t

    def end(self):
        if self.more():
            raise B07Error(self.line, f"'{self.peek().val}' inattendu")

    def expect_op(self, op):
        t = self.next()
        if not t.is_(op):
            raise B07Error(self.line, f"'{op}' attendu au lieu de '{t.val}'")
        return t

    def expect_word(self, *words):
        t = self.next()
        if not t.is_(*words):
            raise B07Error(self.line, f"{' ou '.join(words)} attendu au lieu de '{t.val}'")
        return t.val.upper()

    def expect_id(self):
        t = self.next()
        if t.kind != "id":
            raise B07Error(self.line, f"nom attendu au lieu de '{t.val}'")
        return t

    def channel(self):
        """#n : numéro de canal (1 à 5, comme sur le X-07)."""
        self.expect_op("#")
        e, ty = self.num_expr()
        v = int_literal(e)
        if v is not None and not 1 <= v <= 5:
            raise B07Error(self.line, "canal de fichier : #1 à #5")
        return self.conv(e, ty, "int")

    def type_name(self):
        t = self.next()
        up = t.val.upper()
        ty = TYPES.get(up)
        self.cap, self.cap_given = STR_DEFAULT, False
        if ty == "str" and self.more() and self.peek().is_("*"):
            self.next()
            self.cap_given = True
            e, _ = self.add()
            v = int_literal(e)
            if v is None:
                try:
                    v = int(eval(e.replace("L", "").replace("/", "//"), {"__builtins__": {}}))
                except Exception:
                    raise B07Error(self.line, "STRING * n : n doit être une constante")
            self.cap = v
            if not 1 <= self.cap <= 255:
                raise B07Error(self.line, "STRING * n : n va de 1 à 255")
        if ty == "str":
            self.c.str_cap = max(self.c.str_cap, self.cap)
        if ty:
            return ty
        if t.kind == "id" and t.val.lower() in self.c.records:
            return f"rec:{t.val.lower()}"
        if up in NOT_ON_X07:
            raise B07Error(self.line, f"{up} : {NOT_ON_X07[up]}")
        raise B07Error(self.line, f"type inconnu '{t.val}' (INTEGER, LONG, BOOLEAN, REAL, "
                                  "STRING ou le nom d'un TYPE)")

    def dims(self):
        if not (self.more() and self.peek().is_("(")):
            return None
        self.next()
        dims = []
        while True:
            d = self.const_expr()
            if not 0 <= d <= 4000:
                raise B07Error(self.line, "les bornes d'un tableau vont de 0 à 4000")
            dims.append(d)
            if self.peek().is_(")"):
                break
            self.expect_op(",")
        self.next()
        return dims

    def index_list(self, n, what):
        if not (self.more() and self.peek().is_("(")):
            raise B07Error(self.line, f"'{what}' est un tableau : donnez un indice, par exemple "
                                      f"{what}({', '.join('ijk'[:n] if n <= 3 else ['i'] * n)})")
        self.next()
        idx = self.expr_list(")")
        self.expect_op(")")
        if len(idx) != n:
            raise B07Error(self.line, f"'{what}' a {n} dimension(s), {len(idx)} indice(s) donné(s)")
        return idx

    def element(self, code, var, ty, what):
        """Élément d'un tableau : (code C, taille C de l'élément si STRING)."""
        idx = self.index_list(len(var.dims), what)
        if not var.flat:
            size = f"sizeof({code}{''.join(f'[{i}]' for i in idx)})" if ty == "str" else None
            return code + "".join(f"[{i}]" for i in idx), size
        flat = idx[0]
        for k, i in enumerate(idx[1:], 2):
            flat = f"({flat}) * b07_d{k}_{var.name} + ({i})"
        if ty == "str":
            return f"({code} + ({flat}) * {var.strsize})", var.strsize
        return f"{code}[{flat}]", None

    def first_elem(self, code, v):
        """Adresse du premier élément d'un tableau (passé en paramètre)."""
        if v.flat:
            return code
        return f"&{code}" + "[0]" * (len(v.dims) + (v.ctype == "str"))

    def lvalue(self, name_tok, whole=False):
        """Variable, élément, champ (a.b(2).c...) : (code C, type).  self.ssize : taille
        de la STRING désignée.  whole : un tableau entier peut être donné sans indice
        (self.whole = (tailles, taille d'un élément STRING, adresse du 1er élément))."""
        v = self.c.lookup(name_tok.val, self.line)
        code, ty, what = v.ref, v.ctype, name_tok.val
        self.whole = None
        self.ssize = v.strsize if (v.strsize and not v.dims) else f"sizeof({code})"
        if v.dims and whole and not (self.more() and self.peek().is_("(")):
            self.whole = (v.size_exprs(), v.str_size() if ty == "str" else None,
                          self.first_elem(code, v))
            return code, ty
        if v.dims:
            code, size = self.element(code, v, ty, what)
            if size:
                self.ssize = size
        elif self.more() and self.peek().is_("("):
            raise B07Error(self.line, f"'{what}' n'est pas un tableau")
        while self.more() and self.peek().is_("."):
            self.next()
            if not is_rec(ty):
                raise B07Error(self.line, f"'{what}' n'est pas une variable d'un TYPE : pas de champ")
            rec = self.c.records[ty[4:]]
            f = self.expect_id()
            fld = rec.fields.get(f.val.lower())
            if fld is None:
                raise B07Error(self.line, f"le TYPE {rec.display} n'a pas de champ '{f.val}'")
            what = f"{what}.{f.val}"
            code, ty = f"{code}.bv_{fld.name}", fld.ctype
            self.ssize = f"sizeof({code})"
            if fld.dims and whole and not (self.more() and self.peek().is_("(")):
                self.whole = (fld.size_exprs(), fld.str_size() if ty == "str" else None,
                              self.first_elem(code, fld))
                return code, ty
            if fld.dims:
                code, size = self.element(code, fld, ty, what)
                if size:
                    self.ssize = size
            elif self.more() and self.peek().is_("("):
                raise B07Error(self.line, f"'{what}' n'est pas un tableau")
        return code, ty

    def call_arguments(self, proc, closer):
        """Arguments d'un appel : [(code, type, tableau entier ou None, taille STRING)]."""
        args = []
        if not self.more() or (closer and self.peek().is_(closer)):
            return args
        while True:
            pa = proc.params[len(args)] if len(args) < len(proc.params) else None
            if pa is not None and (pa.rank or pa.mode == "ref" or (pa.mode == "ro" and is_rec(pa.ty))):
                what = ("un tableau" if pa.rank else "BYREF" if pa.mode == "ref"
                        else "un paramètre TYPE")
                t = self.next()
                if t.kind != "id":
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' est {what} : "
                                              "donnez une variable")
                code, ty = self.lvalue(t, whole=bool(pa.rank))
                if pa.mode == "ref" or pa.rank:
                    self.writable(t)
                if self.more() and not self.peek().is_(",") and not (closer and self.peek().is_(closer)):
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' est {what} : donnez "
                                              "une variable, pas un calcul")
                args.append((code, ty, self.whole, self.ssize))
            else:
                e, ty = self.expr()
                args.append((e, ty, None, None))
            if self.more() and self.peek().is_(","):
                self.next()
                continue
            return args

    def call_args(self, proc, args):
        if len(args) != len(proc.params):
            raise B07Error(self.line, f"{proc.name} prend {len(proc.params)} argument(s), "
                                      f"{len(args)} donné(s)")
        out = []
        for pa, (code, ty, whole, size) in zip(proc.params, args):
            want = self.c.tname(pa.ty) + ("()" if pa.rank else "")
            if pa.rank:
                if whole is None or len(whole[0]) != pa.rank or ty != pa.ty:
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' doit être un tableau "
                                              f"{self.c.tname(pa.ty)} à {pa.rank} dimension(s), "
                                              "donné sans indice")
                sizes, strsize, first = whole
                out += [first] + sizes + ([strsize] if pa.ty == "str" else [])
            elif pa.mode == "ro" and is_rec(pa.ty):
                if ty != pa.ty or whole is not None:
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' doit être un "
                                              f"{want}, pas un {self.c.tname(ty)}")
                out.append(self.address(code))
            elif pa.mode == "ref":
                if ty != pa.ty:
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' est BYREF "
                                              f"{self.c.tname(pa.ty)} : donnez une variable de "
                                              f"ce type, pas un {self.c.tname(ty)}")
                if whole is not None:
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' n'est pas un "
                                              "paramètre tableau : donnez un élément")
                if pa.ty == "str":
                    out += [code, size]
                else:
                    out.append(self.address(code))
            elif pa.ty == "str" or ty == "str" or is_rec(pa.ty) or is_rec(ty):
                if pa.ty != ty:
                    raise B07Error(self.line, f"{proc.name} : '{pa.name}' doit être un "
                                              f"{want}, pas un {self.c.tname(ty)}")
                out.append(self.address(code) if is_rec(ty) else code)
            else:
                out.append(self.conv(code, ty, pa.ty))
        return ", ".join(out)

    @staticmethod
    def address(code):
        """&code ; un paramètre par adresse (*bv_x) est déjà l'adresse bv_x."""
        if code.startswith("(*") and code.endswith(")") and code.count("(") == 1:
            return code[2:-1]
        return f"&{code}"

    # ---------------------------------------------------------- temporaires
    def tmp(self):
        n = self.c.tmp_n
        self.c.tmp_n += 1
        self.c.tmp_max = max(self.c.tmp_max, self.c.tmp_n)
        if self.c.tmp_n > 12:
            raise B07Error(self.line, "calcul de texte trop compliqué : coupez-le")
        return f"b07_t{n}"

    def rtmp(self):
        n = self.c.rtmp_n
        self.c.rtmp_n += 1
        self.c.rtmp_max = max(self.c.rtmp_max, self.c.rtmp_n)
        return f"&b07_r{n}"

    # ---------------------------------------------------------- types
    def conv(self, code, frm, to):
        """Code C qui convertit un nombre du type frm au type to."""
        if frm == to or is_rec(frm) or is_rec(to):
            return code
        if to == "real":
            v = int_literal(code)
            if v is not None:
                return self.c.real_const(str(v), self.line)
            t = self.rtmp()
            if frm == "long":
                return f"(b07_rlong({t}, {code}), {t})"
            return f"(r_int({t}, {code}), {t})"
        if frm == "real":
            return f"b07_rtol({code})" if to == "long" else f"b07_rtoi({code})"
        return code

    def num_expr(self):
        e, ty = self.expr()
        return e, self.num(ty)

    def same_kind(self, to, frm, what):
        if (to == "str") != (frm == "str"):
            if what in ("=", "DIM"):
                msg = f"on ne range pas un {self.c.tname(frm)} dans un {self.c.tname(to)}"
            else:
                msg = f"{what} : un {self.c.tname(to)} est attendu, pas un {self.c.tname(frm)}"
            raise B07Error(self.line, msg + " (STR$() et VAL() convertissent)")

    def writable(self, name_tok):
        v = self.c.locals.get(name_tok.val.lower()) if self.c.proc else None
        if v is not None and v.readonly:
            n = name_tok.val
            if v.ctype == "str":
                raise B07Error(self.line, f"'{n}' est un paramètre STRING : il ne change pas "
                                          f"(BYVAL {n} AS STRING en donne une copie modifiable, "
                                          "BYREF change le texte de l'appelant)")
            t = self.c.tname(v.ctype)
            raise B07Error(self.line, f"'{n}' est un paramètre {t} en lecture seule : il ne change "
                                      f"pas (BYREF {n} AS {t} change la variable de l'appelant, "
                                      f"BYVAL {n} AS {t} en donne une copie)")

    def num(self, ty):
        if ty == "str":
            raise B07Error(self.line, "une STRING ne va pas ici (VAL() convertit un texte en "
                                      "nombre)")
        if is_rec(ty):
            raise B07Error(self.line, f"une variable {self.c.tname(ty)} ne va pas ici "
                                      "(prenez l'un de ses champs)")
        return ty

    def params(self):
        """( [BYVAL | BYREF] nom [(,...)] AS type, ... )"""
        params = []
        if self.more() and self.peek().is_("("):
            self.next()
            while not self.peek().is_(")"):
                how = self.next().val.upper() if self.peek().is_("BYVAL", "BYREF") else None
                n = self.expect_id()
                rank = 0
                if self.more() and self.peek().is_("("):
                    self.next()
                    rank = 1
                    while self.peek().is_(","):
                        self.next()
                        rank += 1
                    self.expect_op(")")
                self.expect_word("AS")
                ty = self.type_name()
                cap = self.cap
                if self.cap_given and (rank or how != "BYVAL"):
                    raise B07Error(self.line, f"'{n.val}' : STRING * n seulement avec BYVAL (une "
                                              "copie de n caractères au plus) ; sinon la STRING "
                                              "de l'appelant sert, avec sa taille : écrivez AS STRING")
                if rank:
                    if how == "BYVAL":
                        raise B07Error(self.line, f"'{n.val}()' : un tableau est toujours passé "
                                                  "par adresse (pas de BYVAL)")
                    mode = "ref"
                elif how == "BYREF":
                    mode = "ref"
                elif how == "BYVAL":
                    mode = "copy" if ty == "str" else "val"
                else:
                    mode = "ro" if ty == "str" or is_rec(ty) else "val"
                if any(pa.key == n.val.lower() for pa in params):
                    raise B07Error(self.line, f"deux paramètres s'appellent '{n.val}'")
                params.append(Param(n.val, ty, mode, rank, cap))
                if not self.peek().is_(")"):
                    self.expect_op(",")
            self.next()
        return params

    def args(self, nmin, nmax=None, stop_word=None):
        """Arguments entiers d'une instruction (PSET, LOCATE...)."""
        a = self.expr_list(None, stop_word, to="int")
        if not (nmin <= len(a) <= (nmax if nmax is not None else nmin)):
            want = f"{nmin}" if nmax is None else f"{nmin} à {nmax}"
            raise B07Error(self.line, f"{self.toks[0].val.upper()} prend {want} valeur(s), "
                                      f"{len(a)} donnée(s)")
        if stop_word is None:
            self.end()
        return a

    def expr_list(self, closer, stop_word=None, typed=False, to="long"):
        out = []
        if not self.more() or (closer and self.peek().is_(closer)) or \
                (stop_word and self.peek().is_(stop_word)):
            return out
        while True:
            e, ty = self.expr() if typed else self.num_expr()
            out.append((e, ty) if typed else self.conv(e, ty, "int" if ty == "real" and to == "int"
                                                        else to if ty == "real" else ty))
            if self.more() and self.peek().is_(","):
                self.next()
                continue
            return out

    def const_expr(self):
        v, ty = self.const_value()
        if ty not in INT_TYPES:
            raise B07Error(self.line, "une constante entière est attendue ici")
        return v

    def const_value(self):
        """(valeur, type) d'une expression constante ; un réel garde son texte."""
        if self.more() and self.peek().kind == "str" and (
                self.i + 1 == len(self.toks) or self.toks[self.i + 1].is_(",")):
            return f'"{c_string(self.next().val, self.line)}"', "str"
        k = self.i
        neg = self.more() and self.peek().is_("-")
        if neg:
            k += 1
        if k < len(self.toks) and self.toks[k].kind == "num" and self.is_real_lit(self.toks[k].val) \
                and (k + 1 == len(self.toks) or self.toks[k + 1].is_(",")):
            self.i = k + 1
            text = ("-" if neg else "") + self.toks[k].val
            real_bytes(text, self.line)                    # vérifiée à la compilation
            return text, "real"
        e, ty = self.num_expr()
        if ty == "real":
            raise B07Error(self.line, "CONST réelle : un nombre seul (CONST G = 9.81)")
        try:
            return int(eval(e.replace("L", "").replace("/", "//"), {"__builtins__": {}})), ty
        except Exception:
            raise B07Error(self.line, "une valeur constante est attendue ici")

    @staticmethod
    def is_real_lit(v):
        return not v.startswith("&") and ("." in v or "e" in v.lower())

    def case_tests(self, var, vty):
        tests = []
        while True:
            if self.more() and self.peek().is_("IS"):
                self.next()
                op = self.next()
                if op.val not in CMP:
                    raise B07Error(self.line, f"comparaison attendue après IS au lieu de '{op.val}'")
                e, ety = self.add()
                tests.append(self.arith(var, vty, op.val, e, ety)[0])
            else:
                a, aty = self.add()
                if self.more() and self.peek().is_("TO"):
                    self.next()
                    b, bty = self.add()
                    tests.append(f"({self.arith(var, vty, '>=', a, aty)[0]} && "
                                 f"{self.arith(var, vty, '<=', b, bty)[0]})")
                else:
                    tests.append(self.arith(var, vty, "=", a, aty)[0])
            if not self.more():
                break
            self.expect_op(",")
        return " || ".join(tests)

    # ---------------------------------------------------------- expressions
    # priorités : OR < AND < NOT < comparaisons < + - < * / \ MOD < moins unaire < ^
    def condition(self):
        e, ty = self.num_expr()
        return f"(r_cmp({e}, {self.c.real_const('0', self.line)}) != 0)" if ty == "real" else e

    def truth(self, e, ty):
        self.num(ty)
        return f"(r_cmp({e}, {self.c.real_const('0', self.line)}) != 0)" if ty == "real" else e

    def expr(self):
        a, ta = self.and_expr()
        while self.more() and self.peek().is_("OR"):
            self.next()
            b, tb = self.and_expr()
            a, ta = f"({self.truth(a, ta)} || {self.truth(b, tb)})", "bool"
        return a, ta

    def and_expr(self):
        a, ta = self.not_expr()
        while self.more() and self.peek().is_("AND"):
            self.next()
            b, tb = self.not_expr()
            a, ta = f"({self.truth(a, ta)} && {self.truth(b, tb)})", "bool"
        return a, ta

    def not_expr(self):
        if self.more() and self.peek().is_("NOT"):
            self.next()
            a, ta = self.not_expr()
            return f"(!{self.truth(a, ta)})", "bool"
        return self.compare()

    def compare(self):
        a, ta = self.add()
        if self.more() and self.peek().kind == "op" and self.peek().val in CMP:
            op = self.next().val
            b, tb = self.add()
            return self.arith(a, ta, op, b, tb)
        return a, ta

    def arith(self, a, ta, op, b, tb):
        """a op b : INTEGER < LONG < REAL (réel si l'un des deux l'est)."""
        if ta == "str" and tb == "str":
            if op == "+":
                return f"b07_cat({self.tmp()}, @TMP@, {a}, {b})", "str"
            if op in CMP:
                return f"(strcmp({a}, {b}) {CMP[op]} 0)", "bool"
            raise B07Error(self.line, f"'{op}' ne s'emploie pas avec des STRING (+ les joint)")
        if "str" in (ta, tb):
            raise B07Error(self.line, "texte et nombres ne se mélangent pas (STR$() et VAL() "
                                      "convertissent)")
        self.num(ta), self.num(tb)
        if "real" in (ta, tb) or op == "^":
            ra, rb = self.conv(a, ta, "real"), self.conv(b, tb, "real")
            if op in CMP:
                return f"(r_cmp({ra}, {rb}) {CMP[op]} 0)", "bool"
            if op in R_ARITH:
                t = self.rtmp()
                return f"({R_ARITH[op]}({t}, {ra}, {rb}), {t})", "real"
            if op == "\\":
                t = self.rtmp()
                return f"b07_rtol((r_div({t}, {ra}, {rb}), r_intp({t}, {t}), {t}))", "long"
            raise B07Error(self.line, "MOD ne travaille que sur des entiers (INT() d'abord)")
        if op in CMP:
            return f"({a} {CMP[op]} {b})", "bool"
        cop = {"\\": "/", "MOD": "%"}.get(op, op)
        return f"({a} {cop} {b})", "long" if "long" in (ta, tb) else "int"

    def add(self):
        a, ta = self.mul()
        while self.more() and self.peek().is_("+", "-"):
            op = self.next().val
            b, tb = self.mul()
            a, ta = self.arith(a, ta, op, b, tb)
        return a, ta

    def mul(self):
        a, ta = self.unary()
        while self.more() and self.peek().is_("*", "/", "\\", "MOD"):
            op = self.next().val.upper()
            b, tb = self.unary()
            a, ta = self.arith(a, ta, op, b, tb)
        return a, ta

    def unary(self):
        if self.more() and self.peek().is_("-"):
            self.next()
            if self.more() and self.peek().kind == "num" and not self.power_follows():
                t = self.next()                            # -2.5 : une seule constante
                if self.is_real_lit(t.val):
                    return self.c.real_const("-" + t.val, self.line), "real"
                self.i -= 1
            a, ta = self.unary()
            self.num(ta)
            if ta == "real":
                t = self.rtmp()
                return f"(r_neg({t}, {a}), {t})", "real"
            return f"(-{a})", ta
        if self.more() and self.peek().is_("+"):
            self.next()
            return self.unary()
        return self.power()

    def power_follows(self):
        return self.i + 1 < len(self.toks) and self.toks[self.i + 1].is_("^")

    def power(self):
        a, ta = self.primary()
        while self.more() and self.peek().is_("^"):
            self.next()
            b, tb = self.unary_power()
            a, ta = self.arith(a, ta, "^", b, tb)
        return a, ta

    def unary_power(self):             # 2 ^ -1
        if self.more() and self.peek().is_("-"):
            self.next()
            a, ta = self.unary_power()
            self.num(ta)
            if ta == "real":
                t = self.rtmp()
                return f"(r_neg({t}, {a}), {t})", "real"
            return f"(-{a})", ta
        return self.power()

    def string_function(self, up):
        if up == "INKEY$":
            return f"b07_inkey({self.tmp()})", "str"
        self.expect_op("(")
        args = self.expr_list(")", typed=True)
        self.expect_op(")")
        kinds = {"LEFT$": "sn", "RIGHT$": "sn", "MID$": "sn", "STR$": "n", "CHR$": "n",
                 "UCASE$": "s", "LCASE$": "s", "LEN": "s", "ASC": "s", "INSTR": "ss",
                 "VAL": "s"}[up]
        if up == "MID$" and len(args) == 3:
            kinds = "snn"
        if len(args) != len(kinds):
            want = "2 ou 3" if up == "MID$" else str(len(kinds))
            raise B07Error(self.line, f"{up} prend {want} argument(s), {len(args)} donné(s)")
        a = []
        for k, (code, ty) in zip(kinds, args):
            if k == "s":
                if ty != "str":
                    raise B07Error(self.line, f"{up} : une STRING est attendue, pas un {self.c.tname(ty)}")
                a.append(code)
            else:
                self.num(ty)
                a.append(code if up == "STR$" else self.conv(code, ty, "int"))
        if up == "STR$":
            if args[0][1] == "real":
                return f"b07_rstr({self.tmp()}, {a[0]})", "str"
            return f"b07_str({self.tmp()}, {a[0]})", "str"
        if up == "LEN":
            return f"((int)strlen({a[0]}))", "int"
        if up == "ASC":
            return f"((int)(unsigned char)({a[0]})[0])", "int"
        if up == "INSTR":
            return f"b07_instr({a[0]}, {a[1]})", "int"
        if up == "VAL":
            t = self.rtmp()
            return f"(b07_val({t}, {a[0]}), {t})", "real"
        if up == "CHR$":
            return f"b07_chr({self.tmp()}, {a[0]})", "str"
        if up == "MID$":
            return f"b07_mid({self.tmp()}, @TMP@, {a[0]}, {a[1]}, {a[2] if len(a) > 2 else '-1'})", "str"
        fn = {"LEFT$": "b07_left", "RIGHT$": "b07_right", "UCASE$": "b07_ucase",
              "LCASE$": "b07_lcase"}[up]
        return f"{fn}({self.tmp()}, @TMP@, {', '.join(a)})", "str"

    def num_function(self, up):
        """Fonctions dont le résultat suit le type de l'argument (réel ou entier)."""
        self.expect_op("(")
        args = self.expr_list(")", typed=True)
        self.expect_op(")")
        n = 2 if up in ("MIN", "MAX") else 1
        if len(args) != n:
            raise B07Error(self.line, f"{up} prend {n} argument(s), {len(args)} donné(s)")
        for _, ty in args:
            self.num(ty)
        (a, ta) = args[0]
        if up in ("MIN", "MAX"):
            (b, tb) = args[1]
            if "real" in (ta, tb):
                t = self.rtmp()
                return (f"(b07_r{up.lower()}({t}, {self.conv(a, ta, 'real')}, "
                        f"{self.conv(b, tb, 'real')}), {t})"), "real"
            return f"b07_l{up.lower()}({a}, {b})", "long"
        if ta != "real" and up in ("ABS", "INT", "FIX", "ROUND"):
            return (f"b07_labs({a})", "long") if up == "ABS" else (a, ta)
        ra = self.conv(a, ta, "real")
        t = self.rtmp()
        return f"({R_FUNCS[up]}({t}, {ra}), {t})", "real"

    def primary(self):
        t = self.next()
        if t.kind == "num" and self.is_real_lit(t.val):
            return self.c.real_const(t.val, self.line), "real"
        if t.kind == "num":
            v = t.val
            n = int(v[2:], 16) if v[:2].upper() == "&H" else \
                int(v[2:], 2) if v[:2].upper() == "&B" else int(v)
            return (f"{n}L", "long") if n > 32767 else (str(n), "int")
        if t.kind == "str":
            return f'"{c_string(t.val, self.line)}"', "str"
        if t.is_("("):
            e, ty = self.expr()
            self.expect_op(")")
            return f"({e})", ty
        if t.kind != "id":
            raise B07Error(self.line, f"'{t.val}' inattendu")
        up = t.val.upper()
        key = t.val.lower()
        local = self.c.known(t.val)
        if up in ("TRUE", "FALSE"):
            return ("1" if up == "TRUE" else "0"), "bool"
        if up == "PI":
            return self.c.real_const("3.1415926535898", self.line), "real"
        if up in STR_FUNCS:
            return self.string_function(up)
        if up in NUM_FUNCS and not local:
            return self.num_function(up)
        if up == "RND":
            self.expect_op("(")
            a = self.expr_list(")", to="int")
            self.expect_op(")")
            if len(a) != 1:
                raise B07Error(self.line, "RND(n) : un nombre de 0 à n - 1")
            return f"b07_rnd({a[0]})", "int"
        if up == "EOF" and not local:
            self.expect_op("(")
            if self.more() and self.peek().is_("#"):
                self.next()
            n = self.conv(*self.num_expr(), "int")
            self.expect_op(")")
            return f"(f_eof({n}) != 0)", "bool"
        if up == "GETKEY":
            if self.more() and self.peek().is_("("):
                self.next()
                self.expect_op(")")
            return "((int)(unsigned char)getkey())", "int"
        if up in ("UBOUND", "LBOUND"):
            self.expect_op("(")
            a = self.expect_id()
            self.lvalue(a, whole=True)
            if self.whole is None:
                raise B07Error(self.line, f"{up} : '{a.val}' n'est pas un tableau (donnez-le sans indice)")
            sizes = self.whole[0]
            d = 1
            if self.more() and self.peek().is_(","):
                self.next()
                d = self.const_expr()
            self.expect_op(")")
            if not 1 <= d <= len(sizes):
                raise B07Error(self.line, f"{up} : '{a.val}' a {len(sizes)} dimension(s)")
            if up == "LBOUND":
                return "0", "int"
            sz = sizes[d - 1]
            return (str(int(sz) - 1) if sz.isdigit() else f"({sz} - 1)"), "int"
        if up in NOT_ON_X07 and not local and key not in self.c.procs:
            raise B07Error(self.line, f"{up} : {NOT_ON_X07[up]}")
        if t.val.endswith("$") and key not in self.c.procs:
            raise B07Error(self.line, f"fonction inconnue '{t.val}'")
        if key in self.c.consts and not local:
            v, cty = self.c.consts[key]
            if cty == "str":
                return v, "str"
            if cty == "real":
                return self.c.real_const(v, self.line), "real"
            return (f"{v}L", "long") if abs(v) > 32767 else (f"({v})" if v < 0 else str(v), cty)
        if key in self.c.procs and not (self.c.proc and key in self.c.locals):
            proc = self.c.procs[key]
            if proc.ret is None:
                raise B07Error(self.line, f"{proc.name} est une SUB : elle n'a pas de valeur")
            a = []
            if self.more() and self.peek().is_("("):
                self.next()
                a = self.call_arguments(proc, ")")
                self.expect_op(")")
            args = self.call_args(proc, a)
            if proc.ret == "str":
                # copiée aussitôt : un second appel dans la même expression réutilise
                # le tampon de la fonction
                return f"b07_sset({self.tmp()}, @TMP@, bs_{proc.cname}({args}))", "str"
            if proc.ret == "real":
                r = self.rtmp()
                return f"(bs_{proc.cname}({r}{', ' + args if args else ''}), {r})", "real"
            return f"bs_{proc.cname}({args})", proc.ret
        code, ty = self.lvalue(t)
        if ty == "real":
            return self.address(code), "real"
        return code, ty


def translate(source, path="programme.b07"):
    """Basic07 -> C pour SDCC.  B07Error(ligne, message) en cas d'erreur."""
    return Compiler(source, path).compile()
