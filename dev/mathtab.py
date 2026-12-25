"""tables of exp, log and pow in rt.c, computed with 60 digits:  python3 dev/mathtab.py  replaces them in rt.c"""
from decimal import Decimal as D, getcontext
import struct, os, re
getcontext().prec = 60; ln2 = D(2).ln(); bits = lambda x: struct.unpack('Q', struct.pack('d', x))[0]; dbl = lambda u: struct.unpack('d', struct.pack('Q', u))[0]
def cut(x, n): return dbl(bits(float(x)) & ~((1 << n)-1))                                    # upper part with n zero bits at the end, so that products with small integers are exact
et = []; lt = []; OFF = 0x3fe6000000000000
for i in range(128): v = (ln2*i/128).exp(); f = float(v); et.append((f, float((v-D(f))/v)))
for i in range(128):
    a, b = dbl(OFF+(i << 45)), dbl(OFF+((i+1) << 45)); c = (D(a)+D(b))/2; inv = 1.0 if a <= 1 < b or b == 1 else round(256/float(c))/256; lc = -D(inv).ln(); hi = cut(lc, 20) if inv != 1 else 0.0; lt.append((inv, hi, float(lc-D(hi))))
fmt = lambda t: ', '.join('{'+','.join(float(q).hex() for q in x)+'}' for x in t); eh = cut(ln2/128, 21); lh = cut(ln2, 21)
new = f'''/* tables made by dev/mathtab.py */
static const double et[128][2] = {{{fmt(et)}}};
static const double lt[128][3] = {{{fmt(lt)}}};
#define LN2N_HI {eh.hex()}
#define LN2N_LO {float(ln2/128-D(eh)).hex()}
#define LN2_HI {lh.hex()}
#define LN2_LO {float(ln2-D(lh)).hex()}
/* end of tables */'''
p = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/rt.c'; s = open(p).read(); s2 = re.sub(r'/\* tables made by dev/mathtab\.py \*/.*?/\* end of tables \*/', lambda m: new, s, flags=re.S); assert s2.count('end of tables') == 1; open(p, 'w').write(s2)
