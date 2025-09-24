import sys, os, math
from fractions import Fraction
from lark import Lark, Transformer

#import logging
#logging.basicConfig(level=logging.DEBUG)

sys.setrecursionlimit(100000)

ampl_grammar = """
    ?start: variables function constraints

    ?variables: vardef+

    vardef: "var"i varname (vitem ("," vitem)*)? ";"

    ?vitem: ":=" value            -> vini
          | ">=" value            -> vmin
          | "<=" value            -> vmax

    ?function: "minimize"i funcname ":" expr ";" -> mif
             | "maximize"i funcname ":" expr ";" -> maf
             |                                   -> nof

    ?constraints: constr*

    ?constr: ("subject"i "to"i)? constrname ":" expr rel ";"

    ?expr: prod
         | expr "+" prod                           -> add
         | expr "-" prod                           -> sub

    ?prod: expo
         | prod "*" expo                           -> mul
         | prod "/" expo                           -> div

    ?expo: atom
         | atom "^" expo                           -> pow
         | atom "**" expo                          -> pow

    ?atom: varname                                 -> var
         | const                                   -> val
         | "-" atom                                -> neg
         | "exp" "(" expr ")"                      -> exp
         | "sqrt" "(" expr ")"                     -> sqr2
         | "sqrt" "(" expr "," expr ")"            -> sqrn
         | "log" "(" expr ")"                      -> ln
         | "log10" "(" expr ")"                    -> l10
         | "lg" "(" expr ")"                       -> lg
         | "ln" "(" expr ")"                       -> ln
         | "log" "(" expr "," expr ")"             -> log
         | "sin" "(" expr ")"                      -> sin
         | "cos" "(" expr ")"                      -> cos
         | "tan" "(" expr ")"                      -> tan
         | "asin" "(" expr ")"                     -> arcs
         | "acos" "(" expr ")"                     -> arcc
         | "atan" "(" expr ")"                     -> arct
         | "abs" "(" expr ")"                      -> abs
         | "|" expr "|"                            -> abs
         | "sgn" "(" expr ")"                      -> sgn
         | "sign" "(" expr ")"                     -> sgn
         | "max" "(" expr ("," expr)+ ")"          -> max
         | "min" "(" expr ("," expr)+ ")"          -> min
         | funcname "(" expr ")"                   -> op
         | "(" expr ")"

    ?rel: relop rval

    ?relop: "<="            -> lq
          | "="             -> eq
          | ">="            -> gq
          | "<"             -> ll
          | ">"             -> gg

    ?rval: const

    ?varname: CNAME
    ?funcname: CNAME
    ?constrname: CNAME
    ?value: SIGNED_NUMBER
    ?const: SIGNED_NUMBER

    COMMENT: "#" /[^\\n]/*

    %import common.CNAME
    %import common.SIGNED_NUMBER
    %import common.WS
    %ignore COMMENT
    %ignore WS
"""

class Var:
    def __init__(self):
        self.ind = 0
        self.name = str
        self.vini = float(0)
        self.left = 0
        self.vmin = float('-inf')
        self.vmax = float('+inf')
        self.right = 0
        self.inobjfunc = False
        self.connected = False
        self.constr = list()
        self.tern = list()

class Constr:
    def __init__(self):
        self.connected = False
        self.varlist = list()

class Tern:
    def __init__(self):
        self.ind = 0
        self.head = str
        self.op = str
        self.op1 = str
        self.op2 = str

VAR = dict()
CON = dict()
CONSTR = dict()
RCON = dict()
TERN = dict()
RTERN = dict()
CONNVARS = list()
lastindex_zvar = 0
lastindex_const = 0
objfunc = ''
firstvar = ''
indvar = 1

def create_const(left, vmin, vmax, right):
    global indvar, lastindex_const, CON, RCON
    lastindex_const += 1
    c = Var()
    c.ind = indvar
    indvar += 1
    c.name = '@c' + str(lastindex_const)
    c.left = left
    c.vmin = vmin
    c.vmax = vmax
    c.right = right
    CON[c.name] = c
    RCON[(c.left, c.vmin, c.vmax, c.right)] = c
    return c.name

def create_tern(op, op1, op2):
    global indvar, lastindex_zvar, VAR, TERN, RTERN
    t = RTERN.get((op, op1, op2))
    if not t:
        lastindex_zvar += 1
        v = Var()
        v.ind = indvar
        indvar += 1
        v.name = 'z' + str(lastindex_zvar)
        VAR[v.name] = v
        t = Tern()
        t.ind = v.ind
        t.head = v.name
        t.op = op
        t.op1 = op1
        t.op2 = op2
        v.tern.append(t.head)
        x = VAR.get(op1)
        if x:
            x.tern.append(t.head)
        x = VAR.get(op2)
        if x:
            x.tern.append(t.head)
        TERN[t.head] = t
        RTERN[(t.op, t.op1, t.op2)] = t
    CONNVARS.append(t.head)
    return t.head

def vars_in_objfunc():
    global CONNVARS, VAR
    for h in CONNVARS:
        v = VAR[h]
        v.inobjfunc = True
        v.connected = True
    del CONNVARS[:]

def vars_in_constr(h, n):
    global CONNVARS, CONSTR, VAR
    c = Constr()
    c.name = n
    conn = False
    for v in CONNVARS:
        x = VAR[v]
        if x.connected:
            conn = True
            break
    for v in CONNVARS:
        x = VAR[v]
        c.varlist.append(v)
        x.constr.append(h)
        x.connected = conn
    c.connected = conn
    CONSTR[h] = c
    del CONNVARS[:]

class ampl_transf_tern(Transformer):
    def vini(self, value):
        (value,) = value
        return {'ini': float(value)}
    def vmin(self, value):
        (value,) = value
        return {'min': float(value)}
    def vmax(self, value):
        (value,) = value
        return {'max': float(value)}
    def vardef(self, items):
        global indvar, firstvar, VAR
        v = Var()
        v.ind = indvar
        indvar += 1
        v.name = '$' + str(items[0])
        if not firstvar:
            firstvar = v.name
        values = dict()
        for i in items[1:]:
            values.update(i)
        if 'ini' in values:
            v.vini = values['ini']
        if 'min' in values:
            v.vmin = values['min']
            v.left = 1
        if 'max' in values:
            v.vmax = values['max']
            v.right = 1
        VAR[v.name] = v
        return v.name

    def var(self, name):
        global CONNVARS, VAR
        (name,) = name
        v = '$' + str(name)
        if not (v in VAR):
            print('error: variable ' + str(name) + ' used but undefined')
            sys.exit(1)
        CONNVARS.append(v)
        return v

    def val(self, value):
        (value,) = value
        return create_const(1, float(value), float(value), 1)

    def lq(self, item):
        return '<='
    def eq(self, item):
        return '=='
    def gq(self, item):
        return '>='
    def ll(self, item):
        return '<'
    def gg(self, item):
        return '>'
    def rel(self, items):
        if items[0] == '<=':
            return create_const(0, float('-inf'), float(items[1]), 1)
        if items[0] == '>=':
            return create_const(1, float(items[1]), float('inf'), 0)
        if items[0] == '<':
            return create_const(0, float('-inf'), float(items[1]), 0)
        if items[0] == '>':
            return create_const(0, float(items[1]), float('inf'), 0)
        return create_const(1, float(items[1]), float(items[1]), 1)

    def neg(self, items):
        global CON
        c = items[0]
        if c[0] == '@':
            CON[c].vmin = - CON[c].vmax
            CON[c].vmax = - CON[c].vmin
            return c
        else:
            zero = create_const(1, float(0), float(0), 1)
            return create_tern('SUB', zero, c)
    def add(self, items):
        return create_tern('ADD', items[0], items[1])
    def sub(self, items):
        return create_tern('SUB', items[0], items[1])
    def mul(self, items):
        return create_tern('MUL', items[0], items[1])
    def div(self, items):
        return create_tern('DIV', items[0], items[1])
    def pow(self, items):
        global CON, TERN
        i0 = items[0]
        i1 = items[1]
        if ((i0[0] == '@') and (CON[i0].vmin == CON[i0].vmax) and
            (CON[i0].vmin > 0) and (CON[i0].vmin != 1)):
            return create_tern('EXP', i1, i0)
        elif (i1[0] == '@') and (CON[i1].vmin == CON[i1].vmax):
            if CON[i1].vmin.is_integer():
                return create_tern('POW', i0, i1)
            else:
                f = Fraction(CON[i1].vmin).limit_denominator(1000)
                n = f.numerator
                d = f.denominator
                CON[i1].vmin = float(d)
                CON[i1].vmax = float(d)
                if n == 1:
                    return create_tern('SQR', i0, i1)
                else:
                    c = create_const(1, float(n), float(n), 1)
                    p = create_tern('POW', i0, c)
                    return create_tern('SQR', p, i1)
        print('error: pow parameter unsupported')
        sys.exit(1)
    def exp(self, items):
        e = create_const(1, math.e, math.e, 1)
        return create_tern('EXP', items[0], e)
    def sqr2(self, items):
        two = create_const(1, float(2), float(2), 1)
        return create_tern('SQR', items[0], two)
    def sqrn(self, items):
        global CON
        c = items[1]
        if ((c[0] == '@') and (CON[c].vmin == CON[c].vmax) and
            CON[c].vmin.is_integer()):
            return create_tern('SQR', items[0], c)
        print('error: sqrt parameter unsupported')
        sys.exit(1)
    def l10(self, items):
        ten = create_const(1, float(10), float(10), 1)
        return create_tern('LOG', items[0], ten)
    def lg(self, items):
        two = create_const(1, float(2), float(2), 1)
        return create_tern('LOG', items[0], two)
    def ln(self, items):
        e = create_const(1, math.e, math.e, 1)
        return create_tern('LOG', items[0], e)
    def log(self, items):
        global CON
        c = items[1]
        if ((c[0] == '@') and (CON[c].vmin == CON[c].vmax) and
            (CON[c].vmin > 0) and (CON[c].vmin != 1)):
            return create_tern('LOG', items[0], c)
        print('error: log parameter unsupported')
        sys.exit(1)
    def sin(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('SIN', items[0], zero)
    def cos(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('COS', items[0], zero)
    def tan(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('TAN', items[0], zero)
    def arcs(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('ARCS', items[0], zero)
    def arcc(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('ARCC', items[0], zero)
    def arct(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('ARCT', items[0], zero)
    def abs(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('ABS', items[0], zero)
    def sgn(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('SGN', items[0], zero)
    def max(self, items):
        l = len(items)
        last = create_tern('MAX', items[l-2], items[l-1])
        for i in range(l-3, -1, -1):
            last = create_tern('MAX', items[i], last)
        return last
    def min(self, items):
        l = len(items)
        last = create_tern('MIN', items[l-2], items[l-1])
        for i in range(l-3, -1, -1):
            last = create_tern('MIN', items[i], last)
        return last
    def op(self, items):
        zero = create_const(1, float(0), float(0), 1)
        return create_tern('OP', items[1], zero)

    def mif(self, items):
        global objfunc
        zero = create_const(1, float(0), float(0), 1)
        objfunc = create_tern('ADD', zero, items[1])
        vars_in_objfunc()
        return objfunc

    def maf(self, items):
        global objfunc
        zero = create_const(1, float(0), float(0), 1)
        objfunc = create_tern('SUB', zero, items[1])
        vars_in_objfunc()
        return objfunc

    def nof(self, items):
        global firstvar, objfunc
        zero = create_const(1, float(0), float(0), 1)
        CONNVARS.append(firstvar)
        objfunc = create_tern('ADD', zero, firstvar)
        vars_in_objfunc()
        return objfunc

    def constr(self, items):
        global lastindex_zvar, CON, TERN, RTERN
        t = Tern()
        t.head = items[2]
        t.ind = CON[t.head].ind
        t.op = 'ADD'
        t.op1 = items[1]
        t.op2 = create_const(1, float(0), float(0), 1)
        x = VAR.get(t.op1)
        if x:
            x.tern.append(t.head)
        TERN[t.head] = t
        RTERN[(t.op, t.op1, t.op2)] = t
        name = items[0]
        vars_in_constr(t.head, name)
        return t.head


ampl_tern = Lark(ampl_grammar, parser='lalr', transformer=ampl_transf_tern())
#ampl_tern = Lark(ampl_grammar, debug=True)

if __name__ == '__main__':
    with open(sys.argv[1]) as f:
        tree = ampl_tern.parse(f.read())
    f.close()
    #print(tree.pretty())
    #ampl_transf_tern().transform(tree)

    new = True
    while new:
        new = False
        for n,v in VAR.items():
            if v.connected:
                for i in v.constr:
                    c = CONSTR[i]
                    if not c.connected:
                        c.connected = True
                        for j in c.varlist:
                            vc = VAR[j]
                            if not vc.connected:
                                vc.connected = True
                                new = True

    for h,c in CONSTR.items():
        if not c.connected:
            print('removing disconnected constraint: ' + c.name)
            print('and its variables:')
            print(c.varlist)
            for v in c.varlist:
                if v in VAR:
                    for x in VAR[v].tern:
                        t = TERN.get(x)
                        if t:
                            del TERN[x]
                            del RTERN[(t.op, t.op1, t.op2)]
                    del VAR[v]

    fvar = open(os.path.basename(sys.argv[1]) + '.var', 'w')
    fres = open(os.path.basename(sys.argv[1]) + '.res', 'w')

    varord = sorted(VAR.items(), key = lambda item : item[1].ind)
    conord = sorted(CON.items(), key = lambda item : item[1].ind)
    rternord = sorted(RTERN.items(), key = lambda item : item[1].ind)

    for n,v in varord:
        if n[0] == '$' and v.inobjfunc == 0 and len(v.constr) == 0:
            print('removing disconnected variable: ' + n)
        else:
            if objfunc == v.name:
                v.name = '&' + v.name
            fvar.write(v.name + ' ' +
                       str(v.left) + ' ' + str(v.vmin) + ' , ' +
                       str(v.vmax) + ' ' + str(v.right) + '\n')
    for n,c in conord:
        fvar.write(c.name + ' ' +
                   str(c.left) + ' ' + str(c.vmin) + ' , ' +
                   str(c.vmax) + ' ' + str(c.right) + '\n')
    fvar.write('f&' + objfunc + '\n')
    for l,t in rternord:
        if objfunc == t.head:
            t.head = '&' + t.head
        if objfunc == t.op1:
            t.op1 = '&' + t.op1
        if objfunc == t.op2:
            t.op2 = '&' + t.op2
        fres.write(t.head + ' = ' +
                   str(t.op1) + ' ' + t.op + ' ' + str(t.op2) + '\n')
    fvar.close()
    fres.close()
