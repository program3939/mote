# Mote

One statement per line or `;`. Blocks: indent after `:` (or after `=` for functions). `#` comment. No types, declarations, imports, main or print: a bare expression at top level prints itself (`a,b` space separated).

**Values** int (64 bit), float, "string" (print only), arrays of int/float (any rank). Comparisons give 0/1. Integer literals may use e: `1e6`.

**Operators**, loosest first: `c?a:b` · `or` · `and` · `not` · `== != < <= > >=` · `|` · `^` · `&` · `<< >>` · `+ -` · `* / // %` · unary `- ~` · `**`. `/` is float division, `//` and `%` floor. Prefix words bind tightest: `sqrt x`, `abs x`, `len a`, `sort a`, `int x`, `float x`, `floor x`, `ones x` (popcount).

**Generators** `x<n` (0..n-1) · `x<=n` · `x in a..b` (half open) · `x in a..=b` · `x in a..b by s` · `x in arr` · `x` (range inferred from the array indexed by x) · any condition (filter). Separate by space or comma.

**Quantifiers** `sum gens: expr`, likewise `prod max min count any all argmax argmin`. The body reaches as far right as possible; use parentheses to stop it. `sum a` reduces an array, `min(a,b)` takes values.

**Arrays** `[1,2]`, `[gens: expr]`, `a[i,j]`, `a[-1]`, `a[2:5]`, `a[i]=x`, `a[i]+=x`. An array may refer to its own earlier elements: `f=[i<n: i<2?i:f[i-1]+f[i-2]]`.

**Statements** `x=e` · `a,b=e1,e2` · `x+=e` · `if c:` / `else:` · `while c:` · `for gens:`.

**Functions** `f(x,y)=expr` or an indented block whose last line is the value. Names assigned inside a function, quantifier or array body are local.

**Input** `ints`, `words`, `lines`, `bytes` stream stdin; `a,b=lines` takes the next lines, `arg` is the integer argument. `(tally words)[:k]` prints the k most frequent words with counts.

**Freedom of the compiler** Element order in quantifiers and arrays is unspecified, so bodies must not depend on it. Elementwise float arithmetic is exact IEEE; sums may be reassociated. Indices are not checked unless built with `--check`. Malformed input is not reported: `ints` reads every digit run as a number and wraps on overflow.

```
count n in 2..1e6: all d in 2..=sqrt n: n%d     # primes by trial division
c=[i j: sum k: a[i,k]*b[k,j]]                   # matrix product
argmax n in 1..1e6:                             # longest Collatz chain
 c=0
 while n>1:
  n=n%2?3*n+1:n//2
  c+=1
 c
```
