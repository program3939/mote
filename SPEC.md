# Mote language

Indentation blocks (1 space is enough), `#` comments, no declarations, types, imports or main. Types are inferred for the whole program; a mismatch is a compile error.

**Output** Every bare expression statement prints itself and a newline: `x`, `a,b` (space separated), `"{x:8.2} {n:04} {v:x} {s:q}"` (`q`: JSON string). Lists print space separated, floats in shortest exact form (`2.` prints `2`). `put e` prints without newline. `_=f(x)` discards. Literal braces in strings: `{{ }}`.
**Input** `arg` (first argument as int), `args`, `line`, `lines`, `words`, `ints`, `input`, `read(path)`, `write(path,s)`, `bytes u8list` (raw output), `time`. For driving other programs: `run([prog,args…])` (exit code), `env(name)`, `has(path)`, `drop(path)`, `warn(text)`, `exepath()`.

**Functions** `f(x,y)=x*y+1`, or `f(x)=` and an indented block whose last expression is the value; `return` also works. Several values: `return a,b` / `p,q=f(1)`. One argument needs no parentheses: `f x`, `len a`, `sqrt x`. `a.f(x)` is `f(a,x)`. Assignment makes a local; assigning a global needs `global x`.
**Control** `if c: … elif … else`, `while c:`, `for GENS:`, `break`, `continue`, `c?a:b`, `and or not`, `in`, `not in`.

**Generators** `x<n` (0..n-1), `x<=n`, `x in a..b by s` (end excluded; `..=` included), `x in list`, `i,x in list`, `k,v in map`, bare `i` when an index `a[i]` gives the range. Combine with commas, add conditions: `i<n,j<i,i%j==0`.
Quantifiers: `sum prod min max count any all argmax argmin GENS: e`; `sum list`; `count GENS,cond`; `sort GENS: key` returns the elements ordered by key (tuple keys in parentheses, `-k` descending). `[GENS: e]` list; two ranges make a matrix `m[i,j]`. `[i<n: … a[i-1] …]` assigned to a new name `a` reads its own earlier elements (also 2-D), so tables of recurrences are one line.

**Numbers** 64 bit int (wraps) and float. `/` float, `// %` floor, `**`, `& | ^ << >> >>>` (`>>>` logical), chars `'a'` are ints. `abs floor ceil int float sqrt exp log sin cos tan atan atan2 min max ones` `inf pi`. `int(s,d)`: `d` if the text `s` is no number.
**Lists** `[1,2]`, `[0]*n`, `u8[n] u16 u32 i32 i64 f32 f64` zeroed typed. `a[i]`, `a[-1]` (constant only), `a[i:j]` copies and clamps, `a+b`, `a+=x` or `a.push(x)`, `a+=[…]` extends, `pop insert(i,x) swap(i,j) resize clear copy rev sort len x in a`. Lists, maps and structs are references.
**Strings** immutable bytes; `s[i]` is an int, `s[i:j]` a string. `+ == < in find(t[,from]) split([sep]) join(list,sep) replace upper lower trim starts ends chr str`.
**Maps** `m={}` or `{k:v}`; keys int, float, string or tuple `m[a,b]`. A missing key reads as zero/empty; `m[k]+=1`, `m[k]+=[x]`, `m[a][b]=c` create it. `k in m`, `del(m,k)`, `get(m,k,default)`, `keys vals len`. `tally x` counts elements. Iteration order is unspecified.
**Structs** `struct P x y`, `p=P(1,2)`, `p.x`; missing fields are zero; `nil`. A small struct whose fields are never assigned and that is never compared or `nil` is stored by value (a missing map entry then reads as zeros). `P_add(a,b)= …` defines `+` (also sub mul div mod pow cmp str int).
**Modules** `use big` (integers of any size: `big 5`), `use json` (`j=json s`, `j.at("k").a[0].i`, `.s .f .k`, `str j`), `use md5` (`md5 s`), `use name` loads `name.mo`.

**Errors** stop with `error in line N: …` and exit code 101: index out of range (possibly reported at the start of the failing iteration), malformed number, division by zero, missing file. Using `nil` crashes. Float sums may be reassociated (last digits differ between CPUs).
