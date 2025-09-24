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

    ?constr: ("subject"i "to"i)? constrname ":" expr relop rval ";"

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
        self.vmin = str('-INFINITY')
        self.vmax = str('INFINITY')
        self.inobjfunc = False
        self.connected = False
        self.constr = list()

class Constr:
    def __init__(self):
        self.ind = 0
        self.name = str
        self.body = str
        self.connected = False
        self.varlist = list()

VAR = dict()
CONSTR = dict()
CONNVARS = list()
objfunc = ''
firstvar = ''
indvar = 1
indconstr = 1

def vars_in_objfunc():
    global CONNVARS, VAR
    for h in CONNVARS:
        v = VAR[h]
        v.inobjfunc = True
        v.connected = True
    del CONNVARS[:]

def vars_in_constr(c):
    global CONNVARS, VAR
    conn = False
    for v in CONNVARS:
        x = VAR[v]
        if x.connected:
            conn = True
            break
    for v in CONNVARS:
        x = VAR[v]
        c.varlist.append(v)
        x.constr.append(c.name)
        x.connected = conn
    c.connected = conn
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
        global firstvar, indvar, VAR
        v = Var()
        v.ind = indvar
        indvar += 1
        v.name = 'v_' + str(items[0])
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
        global CONNVARS, var
        (name,) = name
        v = 'v_' + str(name)
        if not (v in VAR):
            print('error: variable ' + str(name) + ' used but undefined')
            sys.exit(1)
        CONNVARS.append(v)
        return v

    def val(self, value):
        (value,) = value
        return str(value)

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

    def neg(self, items):
        return '(-' + items[0] + ')'
    def add(self, items):
        return '(' + items[0] + ' + ' + items[1] + ')'
    def sub(self, items):
        return '(' + items[0] + ' - ' + items[1] + ')'
    def mul(self, items):
        return '(' + items[0] + ' * ' + items[1] + ')'
    def div(self, items):
        return '(' + items[0] + ' / ' + items[1] + ')'
    def pow(self, items):
        return 'pow(' + items[0] + ', ' + items[1] + ')'
    def exp(self, items):
        return 'exp(' + items[0] + ')'
    def sqr2(self, items):
        return 'sqrt(' + items[0] + ')'
    def sqrn(self, items):
        return 'pow(' + items[0] + ', (1 / ' + items[1] + '))'
    def l10(self, items):
        return 'log10(' + items[0] + ')'
    def lg(self, items):
        return 'log2(' + items[0] + ')'
    def ln(self, items):
        return 'log(' + items[0] + ')'
    def log(self, items):
        return '(log(' + items[0] + ') / log(' + items[1] + '))'
    def sin(self, items):
        return 'sin(' + items[0] + ')'
    def cos(self, items):
        return 'cos(' + items[0] + ')'
    def tan(self, items):
        return 'tan(' + items[0] + ')'
    def arcs(self, items):
        return 'asin(' + items[0] + ')'
    def arcc(self, items):
        return 'acos(' + items[0] + ')'
    def arct(self, items):
        return 'atan(' + items[0] + ')'
    def abs(self, items):
        return 'fabs(' + items[0] + ')'
    def sgn(self, items):
        global VAR
        if not 'tmp' in VAR:
            v = Var()
            v.name = 'tmp'
            v.ind = 0
            VAR[v.name] = v
        return '((tmp = ' + items[0] + ') < 0 ? -1 : (tmp > 0 ? 1 : 0))'
    def max(self, items):
        global VAR
        if not 'tmp1' in VAR:
            v1 = Var()
            v1.name = 'tmp1'
            v1.ind = 0
            VAR[v1.name] = v1
        if not 'tmp2' in VAR:
            v2 = Var()
            v2.name = 'tmp2'
            v2.ind = 0
            VAR[v2.name] = v2
        l = len(items)
        last = '((tmp1 = ' + items[l-2] + ') > (tmp2 = ' + items[l-1] + ') ? tmp1 : tmp2)'
        for i in range(l-3, -1, -1):
            last = '((tmp1 = ' + last + ') > (tmp2 = ' + items[i] + ') ? tmp1 : tmp2)'
        return last
    def min(self, items):
        global VAR
        if not 'tmp1' in VAR:
            v1 = Var()
            v1.name = 'tmp1'
            v1.ind = 0
            VAR[v1.name] = v1
        if not 'tmp2' in VAR:
            v2 = Var()
            v2.name = 'tmp2'
            v2.ind = 0
            VAR[v2.name] = v2
        l = len(items)
        last = '((tmp1 = ' + items[l-2] + ') < (tmp2 = ' + items[l-1] + ') ? tmp1 : tmp2)'
        for i in range(l-3, -1, -1):
            last = '((tmp1 = ' + last + ') < (tmp2 = ' + items[i] + ') ? tmp1 : tmp2)'
        return last
    def op(self, items):
        return str(items[0]) + '(' + items[1] + ')'

    def mif(self, items):
        global objfunc
        objfunc = items[1]
        vars_in_objfunc()
        return objfunc

    def maf(self, items):
        global objfunc
        objfunc = '(- ' + items[1] + ')'
        vars_in_objfunc()
        return objfunc

    def nof(self, items):
        global firstvar, objfunc
        objfunc = firstvar
        CONNVARS.append(firstvar)
        vars_in_objfunc()
        return objfunc

    def constr(self, items):
        global indconstr, VAR, CONSTR
        c = Constr()
        c.ind = indconstr
        indconstr += 1
        c.name = 'c_' + items[0]
        if not 'tmp1' in VAR:
            v1 = Var()
            v1.name = 'tmp1'
            v1.ind = 0
            VAR[v1.name] = v1
        if not 'tmp2' in VAR:
            v2 = Var()
            v2.name = 'tmp2'
            v2.ind = 0
            VAR[v2.name] = v2
        if items[2] == '==':
            c.body = '(tmp1 = ' + items[1] + ') == (tmp2 = ' + items[3] + ') ? 0.0 : ((tmp1 = tmp1 - tmp2) > 0 ? tmp1 : -tmp1)'
        elif items[2] == '<=':
            c.body = '(tmp1 = ' + items[1] + ') <= (tmp2 = ' +  items[3] + ') ? 0.0 : tmp1 - tmp2'
        elif items[2] == '<':
            c.body = '(tmp1 = ' + items[1] + ') < (tmp2 = ' +  items[3] + ') ? 0.0 : tmp1 - tmp2'
        elif items[2] == '>=':
            c.body = '(tmp1 = ' + items[1] + ') >= (tmp2 = ' +  items[3] + ') ? 0.0 : tmp2 - tmp1'
        elif items[2] == '>':
            c.body = '(tmp1 = ' + items[1] + ') > (tmp2 = ' +  items[3] + ') ? 0.0 : tmp2 - tmp1'
        CONSTR[c.name] = c
        vars_in_constr(c)
        return c.name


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
                    del VAR[v]

    fc = open(os.path.basename(sys.argv[1]) + '.c', 'w')
    fc.write('#include <math.h>\n')
    fc.write('\n')

    varord = sorted(VAR.items(), key = lambda item : item[1].ind)
    constrord = sorted(CONSTR.items(), key = lambda item : item[1].ind)
    nvar = 0
    for n,v in varord:
        if v.ind > 0:
            fc.write('double ' + n + ';\n')
            nvar += 1
    fc.write('\n')
    nconstr = 0
    for n,c in constrord:
        if c.connected:
            fc.write('double ' + n + ';\n')
            nconstr += 1
    fc.write('\n')
    for n,v in varord:
        if v.ind == 0:
            fc.write('double ' + n + ';\n')
    fc.write('\n')

    fc.write('/* returns the number of variables and constraints */\n')
    fc.write('void problem_size(int *nvar, int *nconstr) {\n')
    fc.write('  *nvar = ' + str(nvar) + ';\n')
    fc.write('  *nconstr = ' + str(nconstr) + ';\n')
    fc.write('}\n')
    fc.write('\n')
    fc.write('/* returns the domain of the variables */\n')
    fc.write('void problem_dom(double *dominf, double *domsup) {\n')
    i = 0
    for n,v in varord:
        if v.ind > 0:
            fc.write('  dominf[' + str(i) + '] = ' + str(v.vmin) + ';\n')
            fc.write('  domsup[' + str(i) + '] = ' + str(v.vmax) + ';\n')
            i += 1
    fc.write('}\n')
    fc.write('\n')
    fc.write('/* evaluates the problem using variable values in var and */\n')
    fc.write('/* returns the value of the objective function in val and */\n')
    fc.write('/* and the constraint violations in array constr          */\n')
    fc.write('void problem_eval(double *var, double *val, double *constr) {\n')
    i = 0
    for n,v in varord:
        if v.ind > 0:
            fc.write('  ' + n + ' = var[' + str(i) + '];\n')
            i += 1
    fc.write('\n')
    fc.write('  *val = ' + objfunc + ';\n')
    fc.write('\n')
    for n,c in constrord:
        if c.connected:
            fc.write('  ' + n + ' = ' + c.body + ';\n')
            fc.write('\n')
    i = 0
    for n,c in constrord:
        if c.connected:
            fc.write('  constr[' + str(i) + '] = ' + n + ';\n')
            i += 1
    fc.write('  return;\n')
    fc.write('}\n')
    fc.close()
