# Guide to the Mote language

This guide walks through the language step by step. The short, complete description is in [SPEC.md](../SPEC.md). `tests/docs.py` compiles and runs every example here and compares it with the output shown.

Contents:

1. [Basic rules](#1-basic-rules)
2. [Output and formatting](#2-output-and-formatting)
3. [Numbers and operators](#3-numbers-and-operators)
4. [Functions](#4-functions)
5. [Conditions and loops](#5-conditions-and-loops)
6. [Generators and quantifiers](#6-generators-and-quantifiers)
7. [Lists and matrices](#7-lists-and-matrices)
8. [Tables from recurrences](#8-tables-from-recurrences)
9. [Strings](#9-strings)
10. [Maps](#10-maps)
11. [Structs](#11-structs)
12. [Input and files](#12-input-and-files)
13. [Modules](#13-modules)
14. [Errors and runtime behaviour](#14-errors-and-runtime-behaviour)
15. [Writing fast programs](#15-writing-fast-programs)

## 1. Basic rules

- A program is a file ending in `.mo`. It runs from top to bottom, there is no `main` function.
- Blocks are formed by indentation. One space is enough.
- `#` starts a comment.
- Variables and types are not declared. The compiler infers all types from the whole program. If two uses do not fit together, that is a compile error.

```mote
# sum of squares
n=10
s=0
for i<n: s+=i*i
s
```
```output
285
```

The same as an expression:

```mote
sum i<10: i*i
```
```output
285
```

## 2. Output and formatting

An expression that stands alone as a statement prints itself and a newline. Several values are separated by commas and printed with spaces in between.

```mote
x=7
x
x,x*x,x/2
[1,2,3]
```
```output
7
7 49 3.5
1 2 3
```

Inside strings, `{...}` evaluates an expression. A colon introduces the format.

```mote
v=3.14159
n=42
"v={v:.2} wide={v:8.2}|"
"{n:6}|{n:06}|{n:x}"
z="quote"
"{z:q} and {{curly braces}}"
```
```output
v=3.14 wide=    3.14|
    42|000042|2a
"quote" and {curly braces}
```

| Format | Meaning |
|---|---|
| `:8` | minimum width 8 |
| `:04` | width 4, padded with zeros |
| `:.3` | three decimal places |
| `:10.2` | width 10, two decimal places |
| `:x` | hexadecimal |
| `:q` | as a JSON string with quotes |

`put e` prints without a newline. `_=f(x)` calls a function and discards the result.

```mote
f(x)=
 put "computing "
 x+1
_=f(1)
f 2
```
```output
computing computing 3
```

## 3. Numbers and operators

There are 64-bit integers, which wrap on overflow, and 64-bit floating point numbers.

| Operator | Meaning |
|---|---|
| `+ - *` | as usual |
| `/` | division, the result is always floating point |
| `//` `%` | integer division and remainder, rounded down as in Python |
| `**` | power |
| `& \| ^ << >>` | bit operations, `>>` keeps the sign |
| `>>>` | logical shift right |
| `== != < <= > >=` | comparisons, also chained: `0<=x<n` |
| `and or not` | logic |

```mote
7/2,7//2,-7//2,-7%3
2**10,2.**.5
1<<40,-8>>1,-1>>>60
'a','a'+1,chr('a'+1)
int "42",float "2.5",int 3.9
int("abc",-1)
```
```output
3.5 3 -4 2
1024 1.4142135623730951
1099511627776 -4 15
97 98 b
42 2.5 3
-1
```

A character in single quotes is an integer. `int` and `float` convert text; if the text is not a number, the program stops with an error message. The second argument of `int` is a default for that case. Mathematical functions: `abs floor ceil sqrt exp log sin cos tan atan atan2 min max ones`, plus the constants `inf` and `pi`. `ones` counts set bits.

## 4. Functions

A one-line function is written as an equation. In an indented block the last expression is the return value, and `return` works too.

```mote
square(x)=x*x
collatz(n)=
 c=0
 while n>1:
  n=n%2?3*n+1:n//2
  c+=1
 c
divide(a,b)=
 return a//b,a%b
square 9
collatz 27
q,r=divide(17,5)
"{q} remainder {r}"
```
```output
81
111
3 remainder 2
```

- With exactly one argument the parentheses are optional: `square 9`, `len a`, `sqrt x`.
- `a.f(x)` means the same as `f(a,x)`.
- An assignment inside a function creates a local variable. To change a global one, write `global name`.
- Functions are generic without further ado, because every combination of argument types gets its own version.

```mote
first(a,n)=a[:n]
first([5,6,7],2)
first("hello",2)
```
```output
5 6
he
```

## 5. Conditions and loops

```mote
for i in 1..=6:
 if i%2==0: continue
 elif i==5: break
 else: "{i} is odd"
x=5
x>3?"big":"small"
```
```output
1 is odd
3 is odd
big
```

`while condition:` works as usual. Counting loops use generators.

## 6. Generators and quantifiers

A generator describes which values a variable takes. Generators appear in `for`, in lists and in quantifiers.

| Notation | Values |
|---|---|
| `i<n` | 0 to n-1 |
| `i<=n` | 0 to n |
| `i in a..b` | a to b-1 |
| `i in a..=b` | a to b |
| `i in a..b by s` | with step s |
| `x in list` | elements |
| `i,x in list` | index and element |
| `k,v in map` | key and value |
| `i` | the range follows from an access `a[i]` |

Several generators and conditions are joined with commas. The rightmost one runs fastest.

```mote
for a<20,b<a,c in 1..b,c*c+b*b==a*a: c,b,a
```
```output
3 4 5
6 8 10
5 12 13
9 12 15
8 15 17
```

Quantifiers combine values: `sum prod min max count any all argmax argmin`.

```mote
a=[3,1,4,1,5,9,2,6]
sum a
max(x in a: x*x)
count x in a,x>2
any x in a: x==9
all x in a: x>0
argmax i: a[i]
sum i: a[i]*i
```
```output
31
81
5
1
1
5
131
```

`sort GENERATORS: key` returns the elements ordered by the key. A leading minus sorts in descending order, a tuple in parentheses sorts by several keys. Sorting is stable.

```mote
w=["pear","apple","fig","kiwi","date"]
sort w
sort x in w: (len x,x)
sort x in w: -len x
```
```output
apple date fig kiwi pear
fig date kiwi pear apple
apple pear kiwi date fig
```

## 7. Lists and matrices

```mote
a=[1,2,3]
a.push(4)
a+=[5,6]
a[0]=10
a,len a,a[-1]
a[1:3]
pop a
x=pop a
x
a.insert(1,99)
a.swap(0,2)
a
rev a
3 in a,7 in a
[0]*5
```
```output
10 2 3 4 5 6 6 6
2 3
5
2 99 10 3 4
4 3 10 99 2
1 0
0 0 0 0 0
```

As a statement, `pop` prints nothing; assign it to a variable to see the removed value. Lists, maps and structs are references. `b=a` does not create a copy, use `copy a` for that.

A list built from a generator is written in square brackets. Two ranges give a matrix, accessed with `m[i,j]`.

```mote
[i<6: i*i]
[x in [5,-2,7,-1],x>0: x*10]
m=[i<3 j<3: i==j?1:i+j]
for i<3: [j<3: m[i,j]]
sum i<3: m[i,i]
```
```output
0 1 4 9 16 25
50 70
1 1 2
1 1 3
2 3 1
3
```

Lists with a fixed, compact number type are created with `u8[n] u16[n] u32[n] i32[n] i64[n] f32[n] f64[n]`. They are filled with zeros.

```mote
n=100
s=u8[n+1]
for i in 2..=n:
 if s[i]: continue
 for j in i*i..=n by i: s[j]=1
count i in 2..=n: not s[i]
```
```output
25
```

## 8. Tables from recurrences

When a list or matrix is assigned to a new name, its body may read elements of the same name that have already been computed. Dynamic programming therefore often fits on one line.

```mote
f=[i<15: i<2?i:f[i-1]+f[i-2]]
f
a="kitten"
b="sitting"
d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
d[-1,-1]
```
```output
0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
3
```

The compiler recognises such dependencies. It computes the edit distance along the diagonals with SIMD instructions.

## 9. Strings

Strings are immutable sequences of bytes. `s[i]` is an integer, `s[i:j]` a string.

```mote
s="  Hello World  "
t=trim s
t,len t,t[0]
upper t,lower t
t.replace("World","Mote")
t.find("World"),t.find("xyz")
t.split(" ")
["a","b","c"].join("-")
t.starts("He"),t.ends("ld"),"o W" in t
x=""
for i<5: x+=str i
x
```
```output
Hello World 11 72
HELLO WORLD hello world
Hello Mote
6 -1
Hello World
a-b-c
1 1 1
01234
```

Repeated appending with `+=` takes linear time in total.

## 10. Maps

Keys may be integers, floating point numbers, strings or tuples. A missing key reads as zero or empty, so there is no need to create entries first.

```mote
m={"red":3,"blue":5}
m["red"]+=1
m["yellow"]+=1
"yellow" in m,"white" in m,m["white"]
for k in sort keys m: "{k:6} {m[k]}"
del(m,"blue")
len m,get(m,"blue",-1)
g={}
for w in ["apple","ant","bear"]: g[w[0]]+=[w]
g['a']
p={}
p[2,3]=7
p[2,3]
c=tally [1,1,2,3,3,3]
c[3]
```
```output
1 0 0
blue   5
red    4
yellow 1
2 -1
apple ant
7
3
```

The iteration order is unspecified. If you need a fixed order, write `sort keys m`.

## 11. Structs

```mote
struct P x y
struct K val next
p=P(1,2)
p.x+=10
p.x,p.y
l=nil
for i<4: l=K(i,l)
s=0
while l:
 s+=l.val
 l=l.next
s
```
```output
11 2
6
```

Missing fields are zero, the empty reference is called `nil`. Operators can be defined through function names: `add sub mul div mod pow cmp str int`.

```mote
struct V x y
V_add(a,b)=V(a.x+b.x,a.y+b.y)
V_str(a)="<{a.x} {a.y}>"
v=V(1,2)+V(3,4)
v
```
```output
<4 6>
```

A small struct whose fields are never changed and which is never compared or `nil` is stored as a value and not behind a reference. The compiler decides this on its own.

## 12. Input and files

| Name | Meaning |
|---|---|
| `arg` | first argument as an integer |
| `args` | all arguments as strings |
| `line` | next line of standard input |
| `lines` `words` `ints` | all lines, words or numbers, read bit by bit |
| `input` | all of standard input |
| `read(path)` `write(path,s)` | read and write files |
| `bytes list` | print raw bytes |
| `time` | time in seconds |

Counting words, most frequent first:

```mote
write("example.txt","a b a c b a")
c=tally read("example.txt").split()
for w in sort k in c: (-c[k],k): "{w} {c[w]}"
```
```output
a 3
b 2
c 1
```

For standard input, the middle line is simply `c=tally words`.

Programs that drive other programs also have these functions. Arguments need parentheses here.

| Name | Meaning |
|---|---|
| `run(list)` | starts a program with arguments, waits and returns its exit code; if it cannot be started, -1 on Windows and 127 on Linux |
| `env(name)` | environment variable, empty if it is missing |
| `has(path)` | whether a file or folder exists |
| `drop(path)` | deletes a file and tells whether that worked |
| `warn(text)` | writes to standard error |
| `exepath()` | path of the running program |

```mote
write("note.txt","x")
has("note.txt"),drop("note.txt"),has("note.txt")
```
```output
1 1 0
```

## 13. Modules

| Module | Contents |
|---|---|
| `use big` | integers of any size |
| `use json` | read and write JSON |
| `use md5` | MD5 checksum |
| `use name` | loads `name.mo` from the folder of the program |

```mote
use big
use json
use md5
x=big 1
for i in 1..=30: x=x*big(i)
x
j=json "{{\"name\":\"Mote\",\"goals\":[1,2,3],\"depth\":{{\"a\":2.5}}}}"
j.at("name").s,len j.at("goals").a,j.at("depth").at("a").f
md5 "hello"
```
```output
265252859812191058636308480000000
Mote 3 2.5
5d41402abc4b2a76b9719d911017c592
```

## 14. Errors and runtime behaviour

A runtime error stops the program with a message and exit code 101.

```mote
a=[1,2,3]
i=3
a[i]
```
```error
error in line 3: index out of range
```

- Indices, division by zero, malformed numbers in text and missing files are checked.
- An index error may be reported at the start of the failing loop iteration, because the compiler moves checks in front of the loop.
- Integers wrap on overflow without a message.
- Access through `nil` crashes the program. There is no message with a line number. The exit code comes from the system: 139 in a shell on Linux, 0xC0000005 on Windows.
- Sums of floating point numbers may be reordered. The last digits can differ between processors.

## 15. Writing fast programs

- Quantifiers and lists built from generators are vectorised when their body only computes with numbers. They are usually faster than an equivalent loop with `push`.
- Matrices (`[i<n j<n: ...]`) are contiguous in memory, lists of lists are not always.
- Large amounts of mutable structs are the weakest spot, because every element lives behind a reference. Several parallel lists of numbers are much faster in that case.
- Fields that are never changed allow the compiler to store small structs directly.
- `--small` roughly halves the program size, but costs speed.
