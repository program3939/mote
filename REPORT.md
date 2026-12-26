# Mote versus Rust: results

Rust side: unchanged foreign original code, `opt-level=3`, LTO and `target-cpu=native`. A factor above 1 means that Mote is better. Best time of 3 to 5 alternating runs, tokens with o200k without comments.

## Verdict per goal

The basis is three independent test rounds with 35 foreign tasks in total. The compiler was frozen each time before the tasks were opened.

| Goal | Reached? | Evidence |
|---|---|---|
| Tokens | **Yes** | 3.1× fewer on average, fewer in 34 of 35 tasks |
| Program size | **Yes, with a restriction** | 50× smaller than normal Rust, but only 1.7× smaller than Rust without the standard library (6 tasks, before the speed work) |
| RAM | **No, not in general** | less in 23 of 35 tasks; often more in tasks with a lot of data, once 6 GB instead of 9 MB in the third round (119 MB by now) |
| Speed | **No, not in general** | third round 1.19× on average, faster in 9 of 17; 0.95× without two poorly comparable tasks |

On average, Mote is about as fast as Rust. It is clearly faster in number loops that the compiler can vectorise, in sorting and in creating many small objects. It is behind with mutable structs in large lists, with big integers and in interpreter loops.

## Third test round (independent)

16 tasks from kostya/LangArena, drawn by a fixed rule, and the only suitable Rust task from lh3/biofast. All 17 could be expressed and yield the official checksum. "Independent" is the frozen compiler. "Afterwards" is the current state, for which the tasks were known, so it is not independent evidence.

| Task | Rust ms | Mote ms | Speed, independent | Speed, afterwards | RAM Rust / Mote (MB) | RAM afterwards | Tokens Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|--:|
| Matrix product, 16 threads | 1630 | 248 | 6.58× | 6.13× | 29.5 / 18.5 | 18.5 | 742 / 105 |
| Filling templates (regex) | 4639 | 752 | 6.17× | 6.22× | 39.4 / 417 | 85.7 | 946 / 382 |
| Counting FASTQ | 471 | 151 | 3.13× | 2.99× | 2.2 / < 0.3 | < 0.3 | 380 / 113 |
| Sorting | 470 | 169 | 2.78× | 2.60× | 7.9 / 6.0 | 6.0 | 372 / 75 |
| Binary trees from objects | 3605 | 1482 | 2.43× | 2.65× | 67.5 / 1154 | 34.1 | 376 / 136 |
| Calculator: parser | 852 | 368 | 2.31× | 2.11× | 18.4 / 10.5 | 4.9 | 2101 / 882 |
| Calculator: interpreter | 1101 | 822 | 1.34× | 1.22× | 50.7 / 21.8 | 29.8 | 2742 / 1038 |
| Writing JSON | 435 | 371 | 1.17× | 1.20× | 13.2 / 132 | 52.6 | 536 / 263 |
| Huffman decoding | 1090 | 931 | 1.17× | 1.36× | 8.6 / 406 | 25.4 | 1932 / 603 |
| Brainfuck, recursive | 1908 | 1917 | 1.00× | 1.00× | 3.5 / 2.6 | 0.8 | 854 / 400 |
| A* search | 1403 | 1541 | 0.91× | 0.94× | 82.2 / 138 | 140 | 1153 / 445 |
| Binary trees in a list | 562 | 695 | 0.81× | 0.85× | 27.6 / 64.0 | 64.0 | 485 / 180 |
| Neural network | 1264 | 1727 | 0.73× | 0.74× | 3.8 / < 0.3 | < 0.3 | 1780 / 590 |
| Maze, breadth-first search | 1263 | 2657 | 0.48× | 0.42× | 180 / 980 | 786 | 2042 / 645 |
| Burrows-Wheeler | 539 | 1797 | 0.30× | 0.56× | 7.3 / 19.9 | 27.3 | 1002 / 351 |
| CRC32 bit by bit | 334 | 1267 | 0.26× | 0.26× | 4.5 / 1.1 | 1.1 | 482 / 128 |
| LZW decoding | 587 | 2283 | 0.26× | 1.06× | 8.9 / 5930 | 119 | 1211 / 338 |
| **Geometric mean** | | | **1.19×** | **1.33×** | | | **3.06× fewer** |
| Median | | | 1.17× | 1.20× | | | 2.85× fewer |

- **Two tasks are not equivalent.** Mote has no regular expressions, so the Mote program searches for the brackets directly. In the matrix product, Rust starts 16 threads on 4 cores and must not reorder sums, while Mote uses one thread and SIMD. Without both it is 0.95× (median 1.00×), afterwards 1.08× (median 1.06×).
- CRC32: the newer LLVM in Rust recognises the bit loop and replaces it with a table. Mote uses LLVM 18, which cannot do this.
- Maze: Rust stores the cells one after the other, Mote behind references.
- LZW: Mote never freed strings that were stored in older lists. This led to the rebuild of the collector.
- During the later measurement the machine ran faster for both sides. Only the factors are comparable, not the milliseconds.
- Three Mote programs initially contained errors or a form the compiler does not understand. They were corrected according to the rules, the compiler stayed unchanged.
- Program size is not comparable here, because the Rust program contains all tasks of the collection. Mote ends up between 5 and 35 KB per task.

## Speed after the rebuild

These numbers show the progress. They are not independent, because the tasks were known during optimisation.

| Collection | before | now |
|---|--:|--:|
| 43 known tasks, mean (median) | 1.48× (1.00×) | 1.83× (1.11×) |
| of these slower than Rust (below 0.97×) | 18 | 11 |
| 30 everyday programs, both versions from this project | not measured | 1.26×, slowest 0.86× |

- The two recursive Fibonacci tasks are not included. Mote is 400 to 800 times faster there, because LLVM removes duplicate calls after inlining. This is a special case.
- After a restart the machine ran faster. The Rust times for "now" were therefore measured again, always alternating with Mote.
- Still clearly slower than Rust: digits of e (0.08×) and pi (0.62×) because of the big integer library, LRU cache (0.62×), fannkuch (0.69×), related posts (0.71×), interval coverage (0.75×) and Brainfuck (0.76×).

**What changed, each time in general:** a collector with two generations, huge memory pages from 32 MB on, register tiling for matrices, small immutable structs as values, loops without index checks, sorting that detects existing order, own functions for exp, log and pow, inlining of small recursions.

**The price:** programs are about 50 % larger on average, because the runtime is now compiled for speed and can do more. With `--small` they are about half the size or smaller.

## Second test round (independent)

Tasks laid down before opening, compiler frozen beforehand. All 8 tasks could be expressed and yielded the same result.

| Task | Rust ms | Mote ms | Speed | RAM Rust / Mote (MB) | Size Rust / Mote (KB) | Tokens Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|
| Hello World | 1.3 | 0.4 | 3.52× | 1.9 / < 0.3 | 296 / 0.7 | 12 / 5 |
| Edit distance | 1248 | 64 | 19.65× | 2.1 / < 0.3 | 306 / 9.5 | 682 / 96 |
| Treap (search tree) | 292 | 324 | 0.90× | 2.1 / 1.3 | 379 / 5.4 | 882 / 240 |
| Fibonacci sum | 513 | 452 | 1.14× | 1.9 / < 0.3 | 304 / 2.2 | 208 / 24 |
| Nested loops | 2122 | 2121 | 1.00× | 2.1 / < 0.3 | 314 / 3.0 | 360 / 48 |
| Munchausen numbers | 2680 | 3219 | 0.83× | 2.0 / < 0.3 | 435 / 1.8 | 202 / 67 |
| Pi by Leibniz | 1065 | 708 | 1.50× | 2.0 / < 0.3 | 329 / 4.3 | 172 / 41 |
| Fibonacci 47 | 8351 | 9379 | 0.89× | 1.9 / < 0.3 | 297 / 1.1 | 51 / 25 |
| **Geometric mean** | | | **1.73×** | | **126× smaller** | **4.24× fewer** |

- The edit distance raises the average a lot. Without it, it is 1.22×, without it and hello world 1.02×.
- Edit distance: Mote recognises the recurrence and computes it diagonally with SIMD, Rust goes through the rows one by one.
- Pi: Mote may reorder sums, Rust may not. The hand-written SIMD version of Rust (nightly) takes 713 ms, Mote 708 ms.
- Treap: the `unsafe` version of Rust takes 253 ms, Mote 324 ms.
- Loops: both programs contain a random number, so the outputs differ.

## First test round

Only the column "independent" is evidence. After that, general weaknesses were fixed while the tasks were known. "Fixed" is the state after these fixes, before the speed work.

| Task | Rust ms | Mote ms | Speed, independent | Speed, fixed | RAM Rust / Mote (MB) | Size Rust / Mote (KB) | Tokens Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|--:|
| N queens | 117 | 169 | 0.76× | 0.69× | 1.9 / < 0.3 | 301 / 5.8 | 387 / 187 |
| Matrix product 1500 | 988 | 1246 | 0.88× | 0.79× | 53.5 / 34.3 | 321 / 11.4 | 291 / 48 |
| Sudoku solver | 3641 | 3821 | 1.03× | 0.95× | 2.0 / < 0.3 | 310 / 12.6 | 2297 / 1338 |
| Interval coverage | 1335 | 1959 | 0.72× | 0.68× | 78.2 / 111.3 | 307 / 11.9 | 1551 / 571 |
| Matrix product 1000 | 713 | 324 | 2.04× | 2.20× | 32.5 / 22.9 | 326 / 13.4 | 541 / 89 |
| Primes with a trie | 153 | 245 | 0.007× | 0.62× | 77.7 / 159.3 | 327 / 16.3 | 1026 / 360 |
| Base64 | 1286 | 1217 | 0.57× | 1.06× | 2.6 / 0.5 | 347 / 17.5 | 410 / 633 |
| Brainfuck interpreter | 1490 | 1899 | 0.31× | 0.78× | 2.2 / < 0.3 | 315 / 9.4 | 994 / 393 |
| JSON, 115 MB | 843 | 615 | 0.40× | 1.37× | 951.8 / 447.4 | 364 / 23.2 | 443 / 154 |
| Related posts | 29 | 60 | 0.40× | 0.48× | 4.9 / 14.8 | 414 / 33.1 | 826 / 289 |
| **Geometric mean** | | | **0.43×** | **0.88×** | | **24× smaller** | **2.59× fewer** |

- The primes were 150× slower in the first test. The cause was a bug that had entered the compiler shortly before freezing.
- In "Related posts" the Mote program initially lacked a trick of the original. It is included in the fixed state.
- In the Brainfuck interpreter, Rust ran without the switch `QUIET` in the independent test and with it in the fixed state. The Rust time is about the same in both cases.
- JSON is compared with the untyped Rust version, which builds a tree like Mote does. The typed version of Rust is about 3× faster than Mote. One of the three results differs in the last digit, because Mote may reorder sums.
- Base64: Rust calls a ready-made library, Mote contains the whole algorithm. That is why Mote has more tokens there.

## Limits and trade-offs

- **References instead of embedded data.** Lists of structs are scattered in memory in Mote, contiguous in Rust. With a lot of data this costs time and RAM (interval coverage). It makes the maze take 786 MB instead of 180 MB. This is the most important area for more speed.
- **RAM.** Programs with little data mainly save the base cost of Rust, about 2 MB. In three tasks of the first round with a lot of data (intervals, primes, related posts) Mote needs more.
- **Size.** A hello world without the standard library is smaller in Rust, at 300 bytes, than in Mote (920 bytes, 776 bytes with `--small`).
- **Floating point sums** can differ in the last digits.
- **Safety.** Access through `nil` crashes. Rust rules out such errors at compile time.
- **Maturity.** The compiler is young. Testing revealed several silent memory errors, the last one during the rebuild of the collector. They are fixed, more are possible.
- **Missing entirely:** threads, networking, regular expressions, random numbers. Four of the 18 tasks of the first development collection (regex, HTTP server, coroutines, secp256k1) are not implemented.
- **RISC-V** works, but without SIMD and tested only in an emulator.

## What was checked

- 156 test programs in seven configurations, three of which deliberately trigger the collector all the time
- 156 language constructs for evaluating every operand exactly once
- 300 sorting cases against Python
- 45 of 45 reference outputs of the development tasks
- several hundred random programs against Python, most recently without any difference
- 3.2 million number conversions against the C library, none wrong

## Code examples

### Fibonacci sum (24 tokens, Rust 208)

```
f(n)=n<=1?n:f(n-1)+f(n-2)
sum i<arg: f i
```

### Matrix product (48 tokens, Rust 291)

```
n=arg
a=[i<n j<n: 1/n/n*(i-j)*(i+j)]
c=[i<n j<n: sum k: a[i,k]*a[k,j]]
c[n//2,n//2]
```

### Edit distance of all pairs (96 tokens, Rust 682)

```
lev(a,b)=
 d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
 d[-1,-1]
r=[i,a in args,j,b in args,i!=j: lev(a,b)]
"times: {len r}"
"min_distance: {min r}"
```

### Evaluating and grouping CSV

```
struct R name dept pay
rows=[]
for i,l in lines:
 if i==0 or not len l: continue
 f=l.split(",")
 rows.push(R(f[0].trim(),f[1].trim(),float f[2]))
by={}
for r in rows: by[r.dept].push(r)
for d in sort keys by:
 q=by[d]
 m=sum(r in q: r.pay)/len q
 top=sort r in q: -r.pay
 "{d:10}|{len q:3}|{m:10.2}|{top[0].name}"
"total {sum(r in rows: r.pay):.1}"
[r in rows,r.pay>50: r.name].join("+")
```

### Search tree as a treap (240 tokens, Rust 882)

```
struct N x y l r
s=1
new(x)=
 global s
 s=s*48271%2147483647
 N(x,s,nil,nil)
merge(a,b)=
 if not a: return b
 if not b: return a
 if a.y<b.y:
  a.r=merge(a.r,b)
  return a
 b.l=merge(a,b.l)
 b
cut(o,v)=
 if not o: return nil,nil
 if o.x<v:
  a,b=cut(o.r,v)
  o.r=a
  return o,b
 a,b=cut(o.l,v)
 o.l=b
 a,o
split(o,v)=
 a,q=cut(o,v)
 b,c=cut(q,v+1)
 a,b,c
t=nil
c=5
n=0
for i in 1..1000000:
 c=(c*57+43)%10007
 a,b,d=split(t,c)
 if i%3==0:
  if not b: b=new c
 elif i%3==1: b=nil
 elif b: n+=1
 t=merge(merge(a,b),d)
n
```

### Shortest paths with a hand-made heap

```
struct E d v
less(a,b)=a.d<b.d or a.d==b.d and a.v<b.v
up(h,x)=
 h.push(x)
 i=len h-1
 while i>0 and less(h[i],h[(i-1)//2]):
  swap(h,i,(i-1)//2)
  i=(i-1)//2
down(h)=
 r=h[0]
 x=pop h
 if len h:
  h[0]=x
  i=0
  while 1:
   c=2*i+1
   if c>=len h: break
   if c+1<len h and less(h[c+1],h[c]): c+=1
   if not less(h[c],h[i]): break
   swap(h,i,c)
   i=c
 r
n=2000
g=[i<n: []]
x=7
for i<n*5:
 x=(x*1103515245+12345)%2147483648
 a=x%n
 x=(x*1103515245+12345)%2147483648
 b=x%n
 g[a].push(E(1+x//n%100,b))
dist=[inf]*n
dist[0]=0.
h=[]
up(h,E(0,0))
while len h:
 e=down h
 if e.d>dist[e.v]: continue
 for q in g[e.v]:
  if e.d+q.d<dist[q.v]:
   dist[q.v]=e.d+q.d
   up(h,E(e.d+q.d,q.v))
count(i<n: dist[i]<inf),sum(i<n,dist[i]<inf: dist[i]),max(i<n,dist[i]<inf: dist[i])
```

## Trying it out

Requires Linux, Python 3.12+ as well as clang and lld 18.

```
./mote -e 'sum x<10: x*x'
./mote run tests/prog/csv.mo < tests/prog/csv.in
./mote build holdout2/fibonacci.mo -o fib && ./fib 40
```

The whole language is described on one page in [SPEC.md](SPEC.md), an introduction is in [docs/GUIDE.md](docs/GUIDE.md). The measuring rules are in [PROTOCOL.md](PROTOCOL.md), and [docs/BENCHMARKS.md](docs/BENCHMARKS.md) explains how to repeat the measurements.
