/* Mote 2 runtime: freestanding, no libc.  Only functions a program calls end up in the binary.

   Memory.  Heap references are 32 bit: address / 8.  Objects have no headers and no reference counts.
     T  bump arena for objects, strings and small buffers      4 GiB .. 16 GiB
     P  grown buffers, with free lists                          16 GiB .. 32 GiB
     S  scratch of the collector                                32 GiB .. 40 GiB
   A region is a loop iteration or a call.  At its end the compiler knows every variable that can still reach
   memory allocated inside it.  Usually there is none and T is reset with one store.  Otherwise the region keeps
   growing until it exceeds a threshold; then the survivors are copied together, starting from those variables
   and from the older objects that a write barrier recorded.  No stack maps, no pauses outside loop boundaries.
   Strings are values: address | length << 35. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64; typedef long long i64; typedef __SIZE_TYPE__ uz;
#define COLD __attribute__((minsize, noinline))
#ifdef SMALL
#define HOT static
#else
#define HOT static inline __attribute__((always_inline))
#endif
#define NI __attribute__((noinline))
#define LIKELY(x) __builtin_expect(!!(x), 1)
#define A(h) ((u8 *)((u64)(h) << 3))
#define TB (1ULL << 32)
#define PB (1ULL << 34)
#define PE (1ULL << 35)

#if defined(__x86_64__)
static long sys(long n, long a, long b, long c, long d, long e, long f) {
  register long r10 __asm__("r10") = d, r8 __asm__("r8") = e, r9 __asm__("r9") = f; long r;
  __asm__ volatile("syscall" : "=a"(r) : "a"(n), "D"(a), "S"(b), "d"(c), "r"(r10), "r"(r8), "r"(r9) : "rcx", "r11", "memory"); return r; }
enum { READ = 0, WRITE = 1, CLOSE = 3, FSTAT = 5, MMAP = 9, MADVISE = 28, EXIT = 60, CLOCK = 228, OPENAT = 257 };
__asm__(".globl _start\n_start: mov %rsp,%rdi\n and $-64,%rsp\n call rt_main\n");
#elif defined(__aarch64__)
static long sys(long n, long a, long b, long c, long d, long e, long f) {
  register long x8 __asm__("x8") = n, x0 __asm__("x0") = a, x1 __asm__("x1") = b, x2 __asm__("x2") = c, x3 __asm__("x3") = d, x4 __asm__("x4") = e, x5 __asm__("x5") = f;
  __asm__ volatile("svc 0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5) : "memory"); return x0; }
enum { READ = 63, WRITE = 64, CLOSE = 57, FSTAT = 80, MMAP = 222, MADVISE = 233, EXIT = 93, CLOCK = 113, OPENAT = 56 };
__asm__(".globl _start\n_start: mov x0,sp\n bl rt_main\n");
#elif defined(__riscv)
static long sys(long n, long a, long b, long c, long d, long e, long f) {
  register long a7 __asm__("a7") = n, a0 __asm__("a0") = a, a1 __asm__("a1") = b, a2 __asm__("a2") = c, a3 __asm__("a3") = d, a4 __asm__("a4") = e, a5 __asm__("a5") = f;
  __asm__ volatile("ecall" : "+r"(a0) : "r"(a7), "r"(a1), "r"(a2), "r"(a3), "r"(a4), "r"(a5) : "memory"); return a0; }
enum { READ = 63, WRITE = 64, CLOSE = 57, FSTAT = 80, MMAP = 222, MADVISE = 233, EXIT = 93, CLOCK = 113, OPENAT = 56 };
__asm__(".globl _start\n_start: mv a0,sp\n call rt_main\n");
#endif

/* stdin window; strings inside it are younger than everything else: they are copied whenever they are stored */
#define IB 65536
static u8 ibuf[64 + IB + 64]; static u8 *ip, *ie; static int eof;
#define IS (ibuf + 64)
#ifdef WINDOW
#define INWIN(p) ((u64)(p) - (u64)ibuf < sizeof ibuf)
#else
#define INWIN(p) 0
#endif

#if defined(__AVX2__)
#include <immintrin.h>
#endif
/* ---- memory primitives */
typedef u8 v16 __attribute__((vector_size(16), aligned(1)));
/* up to 16 bytes, overlapping halves instead of a loop */
HOT void tiny(u8 *d, const u8 *s, uz n) {
  if (n >= 8) { u64 a, b; __builtin_memcpy(&a, s, 8); __builtin_memcpy(&b, s + n - 8, 8); __builtin_memcpy(d, &a, 8); __builtin_memcpy(d + n - 8, &b, 8); }
  else if (n >= 4) { u32 a, b; __builtin_memcpy(&a, s, 4); __builtin_memcpy(&b, s + n - 4, 4); __builtin_memcpy(d, &a, 4); __builtin_memcpy(d + n - 4, &b, 4); }
  else if (n) { u8 a = s[0], b = s[n >> 1], c = s[n - 1]; d[0] = a; d[n >> 1] = b; d[n - 1] = c; } }
/* copies forward, so it also serves overlapping moves to lower addresses; the string instruction only pays for long blocks */
void *memcpy(void *d, const void *s, uz n) { u8 *a = d; const u8 *b = s; if (n <= 16) { tiny(a, b, n); return d; }
#if defined(__x86_64__)
  if (n >= 1024) { __asm__ volatile("rep movsb" : "+D"(a), "+S"(b), "+c"(n) :: "memory"); return d; }
#endif
#ifndef SMALL
  if (n >= 64) { typedef u8 v32 __attribute__((vector_size(32), aligned(1))); v32 x = *(const v32 *)(b + n - 32), y = *(const v32 *)(b + n - 64); u8 *e = a + n - 64; do { v32 p = *(const v32 *)b, q = *(const v32 *)(b + 32); *(v32 *)a = p; *(v32 *)(a + 32) = q; a += 64; b += 64; } while (a < e); *(v32 *)e = y; *(v32 *)(e + 32) = x; return d; }
#endif
  v16 last = *(const v16 *)(b + n - 16); u8 *e = a + n - 16; do { *(v16 *)a = *(const v16 *)b; a += 16; b += 16; } while (a < e); *(v16 *)e = last; return d; }
void *memset(void *d, int c, uz n) { u8 *a = d; if (n < 16) { while (n--) *a++ = c; return d; }
#if defined(__x86_64__)
  if (n >= 1024) { __asm__ volatile("rep stosb" : "+D"(a), "+c"(n) : "a"(c) : "memory"); return d; }
#endif
  v16 v = (v16){} + (u8)c; u8 *e = a + n - 16; do { *(v16 *)a = v; a += 16; } while (a < e); *(v16 *)e = v; return d; }
void *memmove(void *d, const void *s, uz n) { u8 *a = d; const u8 *b = s; if (a <= b || a >= b + n) return memcpy(d, s, n); while (n--) a[n] = b[n]; return d; }
int memcmp(const void *x, const void *y, uz n) { const u8 *a = x, *b = y; while (n >= 8 && *(const u64 *)a == *(const u64 *)b) a += 8, b += 8, n -= 8; for (; n--; a++, b++) if (*a != *b) return *a - *b; return 0; }
HOT void copy(u8 *d, const u8 *s, u64 n) {                          /* short copies without a call */
  if (n > 32) { memcpy(d, s, n); return; }
  if (n > 16) { v16 a = *(const v16 *)s, b = *(const v16 *)(s + n - 16); *(v16 *)d = a; *(v16 *)(d + n - 16) = b; return; }
  tiny(d, s, n); }

/* ---- output through one static buffer; the same writers build strings in memory */
#define OB 8192
static u8 ob[OB + 64]; static u8 *w = ob, *we = ob + OB;            /* write position and limit of the current sink */
COLD static void flushto(u8 *p, i64 n) { while (n > 0) { long k = sys(WRITE, 1, (long)p, n, 0, 0, 0); if (k <= 0) return; p += k; n -= k; } }
COLD void rt_flush(void) { flushto(ob, w - ob); w = ob; }
HOT void room(u32 n) { if (__builtin_expect(w + n > we, 0)) rt_flush(); }
void rt_char(int c) { room(1); *w++ = c; }
#define SP(s) ((u8 *)((s) & (PE - 1)))
#define SN(s) ((u64)(s) >> 35)
#define MK(p, n) ((u64)(p) | (u64)(n) << 35)
static void raw(const u8 *p, u64 n) { if (__builtin_expect(w + n > we, 0)) { rt_flush(); if (n > OB) { flushto((u8 *)p, n); return; } } copy(w, p, n); w += n; }
void rt_puts(u64 s) { raw(SP(s), SN(s)); }
#ifdef SMALL
static u8 *digits(u8 *e, u64 u) { do *--e = '0' + u % 10; while (u /= 10); return e; }
#else
static const char dg2[201] = "00010203040506070809101112131415161718192021222324252627282930313233343536373839404142434445464748495051525354555657585960616263646566676869707172737475767778798081828384858687888990919293949596979899";
HOT u8 *digits(u8 *e, u64 u) { while (u >= 100) { u32 q = u % 100; u /= 100; e -= 2; __builtin_memcpy(e, dg2 + 2 * q, 2); } if (u >= 10) { e -= 2; __builtin_memcpy(e, dg2 + 2 * u, 2); } else *--e = '0' + u; return e; }
#endif
void rt_num(i64 v) { u8 b[24], *e = b + 24, *p = digits(e, v < 0 ? -(u64)v : v); room(24); if (v < 0) *w++ = '-'; copy(w, p, e - p); w += e - p; }
COLD static void padded(const u8 *p, i64 n, i64 width, int fill, int left) {   /* fill: ' ' or '0' */
  i64 k = width - n; if (fill == '0' && n && *p == '-') { rt_char('-'); p++; n--; }
  if (!left) while (k-- > 0) rt_char(fill); raw(p, n); if (left) while (k-- > 0) rt_char(' '); }
COLD void rt_strw(u64 s, i64 width, int left) { padded(SP(s), SN(s), width, ' ', left); }
COLD void rt_numw(i64 v, i64 width, int fill, int base) { u8 b[72], *e = b + 72, *p = e; u64 u = base == 10 && v < 0 ? -(u64)v : v; int up = base == 17; if (up) base = 16;
  do { u32 d = u % base; *--p = d < 10 ? '0' + d : (up ? 'A' : 'a') + d - 10; } while (u /= base); if (v < 0 && base == 10) *--p = '-'; padded(p, e - p, width, fill, 0); }

COLD __attribute__((noreturn)) void rt_exit(i64 c) { if (we == ob + OB) rt_flush(); for (;;) sys(EXIT, c, 0, 0, 0, 0, 0); }
static const char *const why[] = {"index out of range", "not a number", "division by zero", "value out of range", "empty list", "cannot open file", "end of input"};
COLD __attribute__((noreturn)) void rt_trap(i64 code) { rt_flush(); w = ob; we = ob + OB; static const char m[] = "error in line "; rt_puts(MK(m, 14)); rt_num(code >> 4); rt_puts(MK(": ", 2));
  const char *s = why[code & 15]; int n = 0; while (s[n]) n++; rt_puts(MK(s, n)); rt_char('\n'); u8 *p = ob; sys(WRITE, 2, (long)p, w - p, 0, 0, 0); w = ob; for (;;) sys(EXIT, 101, 0, 0, 0, 0, 0); }

/* ---- arenas and regions */
#define INL __attribute__((always_inline))
#define SB PE
#define SE (40ULL << 30)
#ifndef NUR
#define NUR (1ULL << 20)                                               /* a region is collected when it exceeds this size */
#endif
u64 hp = TB;                                                         /* next free byte of T */
u64 rt_rm = 0, rt_r0 = ~0ULL, rt_pin1 = ~0ULL;                        /* current region start, outermost region start, lowest place outside that refers into the region */
static u64 pinacc = ~0ULL, rthr = NUR, hw = TB, pp = PB; static u32 fl[40];
typedef struct { u32 o, t; } Rem; static Rem *const rs = (Rem *)SB; static u64 rsn, rsb;                     /* recorded older containers and their type */
typedef struct { u32 o, b; } Own; static Own *const pl = (Own *)(SB + (1ULL << 30)); static u64 pln, plb;     /* P buffers of containers that are young for some region */
typedef struct { u64 rm, pin, acc, rsb, thr, plb, rs0; } Reg; static u32 rdepth;
COLD static void heap(void) { sys(MMAP, TB - 65536, SE - TB + 65536, 3, 0x4032, -1, 0); }             /* readable margin in front: kernels load whole vectors around array ends */
COLD static void huge(u64 p, u64 n) { u64 a = (p + 4095) & ~4095ULL; sys(MADVISE, a, (p + n - a) & ~4095ULL, 14, 0, 0, 0); }
HOT u64 talloc(u64 n) { u64 p = (hp + 7) & ~7ULL; hp = p + ((n + 7) & ~7ULL); if (__builtin_expect(n >= 8 << 20, 0)) { if (hp > PB - 65536) rt_trap(3); huge(p, n); } return p; }
COLD void rt_hugeat(void *p, u64 n) { huge((u64)p, n); }
/* work space of kernels, with room for vector overshoot.  Wavefront kernels also read up to 256 bytes around their operands, which may
   be constants or static arrays at either end of the program image: map the neighbouring pages */
extern u8 _end[]; static u8 margins;
void *rt_alloc(i64 n) { if (!margins) { margins = 1; sys(MMAP, 0x200000 - 65536, 65536, 1, 0x100032, -1, 0); sys(MMAP, ((u64)_end + 65535) & ~65535ULL, 65536, 1, 0x100032, -1, 0); u64 q = ((u64)_end + 4095) & ~4095ULL, z = ((u64)_end + 65535) & ~65535ULL; if (z > q) sys(MMAP, q, z - q, 1, 0x100032, -1, 0); }
  return (void *)(talloc(n + 576) + 64); }
u64 rt_new(u64 n) { return talloc(n); }
HOT int cls(u64 n) { return n <= 16 ? 4 : 64 - __builtin_clzll(n - 1); }
static u64 palloc(u64 n) { int c = cls(n); u32 h = fl[c]; if (h) { fl[c] = *(u32 *)A(h); return (u64)A(h); } u64 p = (pp + 7) & ~7ULL; pp = p + ((n + 7) & ~7ULL); if (n >= 8 << 20) huge(p, n); return p; }
static void pfree(u64 p, u64 b) { if (p >= PB && b >= 16) { int k = 63 - __builtin_clzll(b); *(u32 *)p = fl[k]; fl[k] = p >> 3; } }
static void owns(u32 o, u64 p) { if ((u64)o << 3 >= rt_r0 && p >= PB) pl[pln++] = (Own){o, p >> 3}; }
HOT int inT(u64 p) { return p - rt_r0 < PB - rt_r0 && rt_r0 != ~0ULL; }                                        /* allocated inside any active region */
HOT void hiwater(void) { if (hp > hw) hw = hp; }
/* barriers: variable or container outside the region receives something from inside */
NI void rt_pin(u32 o, u32 v, u32 t) { u64 a = (u64)o << 3, b = (u64)v << 3; if (b > a && b >= rt_r0 && b < PB) { for (u64 i = rsn, k = 0; i > rsb && k < 8; k++) if (rs[--i].o == o) return; rs[rsn++] = (Rem){o, t}; } }
/* an older list received many references at once */
void rt_pinlist(u32 o, u32 t) { if ((u64)o << 3 < rt_rm) { for (u64 i = rsn, k = 0; i > rsb && k < 8; k++) if (rs[--i].o == o) return; rs[rsn++] = (Rem){o, t}; } }
INL void rt_pinin(u32 o, u32 v, u32 t) { if (__builtin_expect((u64)v << 3 >= rt_r0 && (u64)o << 3 < rt_rm, 0)) rt_pin(o, v, t); }
INL void rt_pinat(u64 b, u64 lim) { if (b >= rt_r0 && b < PB && lim < rt_pin1) rt_pin1 = lim; }
NI u64 rt_keep(u64 s) { u8 *p = SP(s); u64 n = SN(s); if (!n || !inT((u64)p) && !INWIN(p)) return s; u64 q = pp; if (n >= 8 << 20) huge(q, n); pp += n; memcpy((u8 *)q, p, n); return MK(q, n); }
NI u64 rt_win(u64 s) { u64 n = SN(s), q = hp; hp += n; memcpy((u8 *)q, SP(s), n); return MK(q, n); }                        /* out of the input window */
INL u64 rt_own(u64 s) { return INWIN(SP(s)) ? rt_win(s) : s; }
INL u64 rt_kin(u32 o, u64 s) { return __builtin_expect((u64)o << 3 < rt_rm, 0) ? rt_keep(s) : rt_own(s); }
const u64 rt_fr = NUR / 4;                                              /* a function opens a region of its own when the surrounding one is at least this large */
NI void rt_enter(Reg *s) { *s = (Reg){rt_rm, rt_pin1, pinacc, rsb, rthr, plb, rsn}; rt_rm = hp; if (!rdepth++) rt_r0 = hp; rt_pin1 = pinacc = ~0ULL; rsb = rsn; plb = pln; rthr = NUR; }
NI void rt_leave(Reg *s) { u64 o = s->rm, p = rt_pin1 < pinacc ? rt_pin1 : pinacc; u64 lim = NUR > 1 && rthr > NUR ? rt_rm - o + 2 * (hp - rt_rm) : 0;      /* what a collection in here found alive need not be examined again right away by the enclosing region */
  rt_rm = o; rthr = s->thr > lim ? s->thr : lim; plb = s->plb; rdepth--; if (!o) { rt_r0 = rt_pin1 = pinacc = ~0ULL; rsn = rsb = pln = plb = 0; return; }
  u64 j = s->rs0; for (u64 i = j; i < rsn; i++) if ((u64)rs[i].o << 3 < o) rs[j++] = rs[i]; rsn = j; rsb = s->rsb; pinacc = s->acc; if (p >= o) p = ~0ULL; rt_pin1 = p < s->pin ? p : s->pin; }
static struct { u64 end, lim; } ap[4]; static u32 apn;                                                        /* strings being appended to: end of text, end of reserved space */
NI static int iterslow(void) { if (rt_pin1 >= rt_rm && rsn == rsb) { u64 k = plb; for (u64 i = plb; i < pln; i++) { u32 *h = (u32 *)A(pl[i].o); if ((u64)pl[i].o << 3 < rt_rm) { if (~pl[i].b) pl[k++] = pl[i]; } else if (h[0] == pl[i].b) pfree((u64)h[0] << 3, (u64)h[2] * h[3]); } pln = plb = k; for (int i = 0; i < 4; i++) if (ap[i].lim > rt_rm) ap[i].end = 0;                                      /* reserves inside the region are gone, older ones stay */
  hiwater(); hp = rt_rm; return 0; } return hp - rt_rm > rthr; }
/* end of an iteration: 1 = the compiler shall run a collection with the region's live variables */
INL _Bool rt_iter(void) { if (__builtin_expect(rt_pin1 >= rt_rm && rsn == rsb && pln == plb, 1)) { hiwater(); hp = rt_rm; return 0; } return iterslow(); }
_Bool rt_big(void) { return hp - rt_rm > rthr; }

/* ---- collector.  Type table: kind, size, number of references, then (offset, type) pairs.  kind 1 string, 2 struct, 3 list, 4 map, 5 matrix */
extern const u32 rt_types[]; extern const u32 rt_typeix[];
static u64 gtop, gto, gdelta, gscan, wn; static u64 *gmark; static Rem *const wl = (Rem *)(SB + (3ULL << 30));
#define YOUNG(p) ((p) - rt_rm < gtop - rt_rm)
HOT u64 gput(u64 from, u64 n) { u64 q = gto; memcpy((u8 *)(q + gdelta), (u8 *)from, n); gto = q + n; return q; }
static u64 gstr(u64 s) { u64 p = (u64)SP(s), n = SN(s); if (!n || !YOUNG(p) && !INWIN(p)) return s; return MK(gput(p, n), n); }
static u32 gref(u32 h, u32 t) { u64 a = (u64)h << 3; if (!YOUNG(a)) return h; u64 i = (a - rt_rm) >> 3; if (gmark[i >> 6] >> (i & 63) & 1) return *(u32 *)a;
  const u32 *d = rt_types + rt_typeix[t]; gto = (gto + 7) & ~7ULL; u64 q = gput(a, d[0] == 2 ? d[1] : 16);
  if (d[0] != 2) { u32 *o = (u32 *)a, *n = (u32 *)(q + gdelta); u64 b = (u64)o[0] << 3; if (YOUNG(b)) { u64 z = d[0] == 4 ? ((u64)o[2] + 2) * d[1] : (u64)o[1] * (d[0] == 5 ? o[3] : 1) * d[1]; if (!o[2]) z = 0; if (d[0] == 4) gto = (gto + 63) & ~63ULL; n[0] = gput(b, z) >> 3; if (d[0] == 3) n[2] = o[1]; gto = (gto + 7) & ~7ULL; } }
  gmark[i >> 6] |= 1ULL << (i & 63); *(u32 *)a = q >> 3; if (d[2]) wl[wn++] = (Rem){q >> 3, t}; return q >> 3; }
static void gslots(u8 *p, const u32 *d) { for (u32 i = 0; i < d[2]; i++) { u8 *f = p + d[3 + 2 * i]; u32 t = d[4 + 2 * i]; if (t == 1) *(u64 *)f = gstr(*(u64 *)f); else *(u32 *)f = gref(*(u32 *)f, t); } }
static void gobj(u64 a, u32 t) { const u32 *d = rt_types + rt_typeix[t]; if (d[0] == 2) { gslots((u8 *)a, d); gscan += d[1]; return; } u32 *h = (u32 *)a; u64 b = (u64)h[0] << 3; if (b >= rt_rm && b < rt_rm + (gto - rt_rm)) b += (u64)a >= gtop ? gdelta : 0; if (!h[2]) return;
  u64 n = d[0] == 4 ? (u64)h[2] + 2 : (u64)h[1] * (d[0] == 5 ? h[3] : 1); gscan += n * d[1]; for (u64 i = 0; i < n; i++) gslots((u8 *)b + i * d[1], d); }
NI void rt_cbegin(void) { gtop = (hp + 15) & ~15ULL; gto = rt_rm; gdelta = gtop - rt_rm; gmark = (u64 *)(SB + (5ULL << 30)); memset(gmark, 0, ((gtop - rt_rm) >> 9) * 8 + 8); wn = gscan = 0; }
NI u64 rt_croot(u64 v, u32 t) { return t == 1 ? gstr(v) : gref(v, t); }
NI void rt_cend(void) { u64 rn = rsn - rsb, hm = rn < 2 ? 1 : (2ULL << (64 - __builtin_clzll(rn))) - 1; u32 *hs = (u32 *)(SB + (6ULL << 30)); memset(hs, 0, (hm + 1) * 4);      /* every recorded container exactly once: its references are updated in place */
  u64 kept = rsb; for (u64 i = rsb; i < rsn; i++) { u32 o = rs[i].o; if (YOUNG((u64)o << 3)) continue;                /* itself about to move: found from the roots, its entry must go */
   u64 j = o * 0x9E3779B1u & hm; while (hs[j] && hs[j] != o) j = (j + 1) & hm; if (hs[j]) continue; hs[j] = o; rs[kept++] = rs[i]; gobj((u64)o << 3, rs[kept - 1].t); }
  rsn = kept;
  while (wn) { wn--; Rem r = wl[wn]; gobj(((u64)r.o << 3) + gdelta, r.t); }
  u64 k = plb; for (u64 i = plb; i < pln; i++) { u64 a = (u64)pl[i].o << 3; if (YOUNG(a)) { u64 j = (a - rt_rm) >> 3; if (gmark[j >> 6] >> (j & 63) & 1) { pl[k++] = (Own){*(u32 *)a, pl[i].b}; } else { u32 *h = (u32 *)a; if (h[0] == pl[i].b) pfree((u64)h[0] << 3, (u64)h[2] * h[3]); } } else pl[k++] = pl[i]; } pln = k;
  u64 n = gto - rt_rm; memmove((u8 *)rt_rm, (u8 *)rt_rm + gdelta, n); if (gto + gdelta > hw) hw = gto + gdelta; hp = gto; rthr = 3 * n + gscan + NUR; if (n > (gtop - rt_rm) / 4 * 3) rthr += n < 4 << 20 ? 9 * n : 36 << 20;     /* nearly everything survived: a growing structure, look again later, but waste at most 36 MB on that guess */
  for (int i = 0; i < 4; i++) if (ap[i].lim > rt_rm) ap[i].end = 0;                                      /* reserves inside the region are gone, older ones stay */
 
  if (rsn > rsb) { rt_rm = hp; if (rt_pin1 < pinacc) pinacc = rt_pin1; rt_pin1 = ~0ULL; rsb = rsn; plb = pln; if (rdepth == 1) { rt_r0 = hp; rsn = rsb = 0; pln = plb = 0; } } }          /* survivors of the outermost region are permanent from now on */

/* ---- 64 bytes at once: bit i set when byte i satisfies the test */
#if defined(__SSE2__) || defined(__ARM_NEON)
typedef u8 v64 __attribute__((vector_size(64), aligned(1))); typedef _Bool b64 __attribute__((ext_vector_type(64)));
#define MASK64(test) ({ b64 b_ = __builtin_convertvector((test), b64); u64 m_; __builtin_memcpy(&m_, &b_, 8); m_; })
#define SIMD64 1
#endif

/* ---- lists: header {data, len, cap, columns of a matrix or element size of a grown list}, data is a separate buffer */
typedef struct { u32 d, n, c, m; } L;
#define LH(h) ((L *)A(h))
u32 rt_list(u64 n, u64 es) { if (n >> 32) rt_trap(3); u64 p = talloc(16 + n * es); L *l = (L *)p; l->d = (p + 16) >> 3; l->n = l->c = n; l->m = 0; return p >> 3; }
u32 rt_zeros(i64 n, u64 es) { if (n < 0) n = 0; u64 p0 = hp; u32 h = rt_list(n, es); if (p0 < hw) memset(A(LH(h)->d), 0, n * es); return h; }
void rt_clear0(u32 h, u64 es) { L *l = LH(h); memset(A(l->d), 0, l->n * (l->m ? l->m : 1) * es); }
u32 rt_matrix(i64 r, i64 c, u64 es) { if (r < 0) r = 0; if (c < 0) c = 0; u32 h = rt_list(r * c, es); LH(h)->n = r; LH(h)->m = c; return h; }
__attribute__((aligned(16))) const u32 rt_empty[4] = {0};              /* what a missing list or map reads as */
NI void rt_grow(u32 h, u64 need, u64 es) { if (A(h) == (u8 *)rt_empty) rt_trap(4);
  L *l = LH(h); u64 cap = l->c, nc = cap * 2 < need ? need : cap * 2; if (nc < 4) nc = 4; u64 old = (u64)l->d << 3, end = old + ((cap * es + 7) & ~7ULL); if (nc >> 32) rt_trap(3);
  if (cap && end == hp && (u64)h << 3 >= rt_rm && old >= TB && old < PB) { nc = (nc * es + 7) / 8 * 8 / es; hp = old + ((nc * es + 7) & ~7ULL); l->c = nc; return; }   /* last object: extend in place */
  if (cap && end == pp) { pp = old + ((nc * es + 7) & ~7ULL); l->c = nc; if (nc * es >= 16 << 20 && cap * es < 16 << 20) huge(old, 1ULL << 30); return; }
  u64 b = nc * es, c = cls(b); int young = (u64)h << 3 >= rt_rm && rt_rm; b = 1ULL << c; nc = b / es;
  u64 p = young ? talloc(b) : palloc(b); memcpy((u8 *)p, (u8 *)old, l->n * es); if (cap && !young) pfree(old, cap * es);
  l->d = p >> 3; l->c = nc; l->m = es; if (!young) owns(h, p); }
void rt_resize(u32 h, i64 n, u64 es) { L *l = LH(h); if (n < 0) rt_trap(3); if (n > l->c) rt_grow(h, n, es); if (n > l->n) memset(A(l->d) + l->n * es, 0, (n - l->n) * es); l->n = n; }
u32 rt_sub(u32 h, i64 a, i64 b, u64 es, i64 line) { L *l = LH(h); if (a < 0) a += l->n; if (b < 0) b += l->n; if (b > l->n) b = l->n; if (a < 0) a = 0; (void)line; i64 n = b > a ? b - a : 0; u32 r = rt_list(n, es); memcpy(A(LH(r)->d), A(l->d) + a * es, n * es); return r; }
void rt_extend(u32 h, u32 g, u64 es) { L *l = LH(h), *m = LH(g); u64 k = m->n; if (l->n + k > l->c) rt_grow(h, l->n + k, es); memcpy(A(l->d) + l->n * es, A(m->d), k * es); l->n += k; }
u32 rt_cat2(u32 a, u32 b, u64 es) { u32 r = rt_list((u64)LH(a)->n + LH(b)->n, es); memcpy(A(LH(r)->d), A(LH(a)->d), LH(a)->n * es); memcpy(A(LH(r)->d) + LH(a)->n * es, A(LH(b)->d), LH(b)->n * es); return r; }
/* k copies of a list: the first is copied, then the filled part is copied on in blocks that stay in the cache */
void fill(u8 *d, const u8 *s, u64 b, u64 n) { if (!n) return; if (b == 1) { memset(d, *s, n); return; } memcpy(d, s, b); u64 k = b; while (k < n) { u64 m = k <= 1 << 17 ? k : k - k % b < 1 << 17 ? k : (1 << 17) / b * b; if (!m) m = b; if (m > n - k) m = n - k; memcpy(d + k, d, m); k += m; } }
u32 rt_rep(u32 a, i64 k, u64 es) { L *l = LH(a); if (k < 0) k = 0; u64 b = l->n * es; u32 r = rt_list(l->n * k, es); u8 *s = A(l->d); u64 z = b; while (z && !s[z - 1]) z--; if (!z) { u64 p = (u64)A(LH(r)->d); if (p < hw) memset((u8 *)p, 0, b * k); return r; } fill(A(LH(r)->d), s, b, b * k); return r; }
void rt_insert(u32 h, i64 i, u64 es, i64 line) { L *l = LH(h); if (i < 0 || i > l->n) rt_trap(line << 4); if (l->n == l->c) rt_grow(h, l->n + 1, es); u8 *p = A(l->d) + i * es; memmove(p + es, p, (l->n - i) * es); l->n++; }
void rt_remove(u32 h, i64 i, u64 es) { L *l = LH(h); u8 *p = A(l->d) + i * es; l->n--; memmove(p, p + es, (l->n - i) * es); }

/* ---- strings */
HOT u64 newstr(u64 n) { u64 p = hp; hp += n; if (__builtin_expect(n >= 8 << 20, 0)) huge(p, n); return p; }        /* strings are packed, objects align themselves */
HOT void align(void) { hp = (hp + 7) & ~7ULL; }                                                                 
/* text as a JSON string: quotes, backslashes and control characters escaped */
void rt_quote(u64 s) { const u8 *p = SP(s), *e = p + SN(s); rt_char('"'); for (;;) { const u8 *q = p;
#ifdef SIMD64
  typedef _Bool b16 __attribute__((ext_vector_type(16)));
  for (; q < e; q += 16) { v16 x = *(const v16 *)q; b16 b = __builtin_convertvector((x < 32) | (x == '"') | (x == 92), b16); u16 m; __builtin_memcpy(&m, &b, 2); if (m) { q += __builtin_ctz(m); break; } }
#else
  while (q < e && *q >= 32 && *q != '"' && *q != 92) q++;
#endif
  if (q > e) q = e; if (q > p) rt_puts(MK(p, q - p)); if (q == e) break; u8 c = *q; const char *t = "\bb\tt\nn\ff\rr\"\"\\\\"; rt_char(92); for (; *t && *t != c; t += 2); if (*t) rt_char(t[1]); else { rt_puts(MK("u00", 3)); rt_char("0123456789abcdef"[c >> 4]); rt_char("0123456789abcdef"[c & 15]); } p = q + 1; } rt_char('"'); }
u64 rt_cat(u64 a, u64 b) { u64 n = SN(a), m = SN(b); if (!n) return b; if (!m) return a; if ((n + m) >> 29) rt_trap(3); u64 e = (u64)SP(a) + n;
  if (e == hp && e > TB && (u64)SP(a) >= rt_rm) { newstr(m); copy((u8 *)e, SP(b), m); return MK(SP(a), n + m); }
  u64 p = newstr(n + m); copy((u8 *)p, SP(a), n); copy((u8 *)p + n, SP(b), m); return MK(p, n + m); }
/* s += t: reserve space so that repeated appends are linear */
u64 rt_app(u64 a, u64 b) { u64 n = SN(a), m = SN(b); if (!m) return a; if ((n + m) >> 29) rt_trap(3); u64 e = (u64)SP(a) + n;
  static u32 al; if (LIKELY(ap[al].end == e && n && e + m <= ap[al].lim)) { copy((u8 *)e, SP(b), m); ap[al].end = e + m; return MK(SP(a), n + m); }        /* same string as last time */
  for (int i = 0; i < 4; i++) if (ap[i].end == e && n) { al = i; if (e + m <= ap[i].lim) { copy((u8 *)e, SP(b), m); ap[i].end = e + m; return MK(SP(a), n + m); } if (ap[i].lim == hp && (u64)SP(a) >= rt_rm) { hp = ap[i].lim = e + 2 * m + n / 2;      /* never across the start of a region */
      copy((u8 *)e, SP(b), m); ap[i].end = e + m; return MK(SP(a), n + m); } }
  u64 c = (n + m) * 2 < 32 ? 32 : (n + m) * 2, p = newstr(c); if (rt_rm) pl[pln++] = (Own){TB >> 3, ~0u};      /* a reset must forget the reserve */
  copy((u8 *)p, SP(a), n); copy((u8 *)p + n, SP(b), m); ap[apn & 3].end = p + n + m; ap[apn++ & 3].lim = p + c; return MK(p, n + m); }
_Bool rt_seq(u64 a, u64 b) { if (a == b) return 1; u64 n = SN(a); if (n != SN(b)) return 0; const u8 *p = SP(a), *q = SP(b); while (n >= 8) { if (*(const u64 *)p != *(const u64 *)q) return 0; p += 8; q += 8; n -= 8; } while (n--) if (*p++ != *q++) return 0; return 1; }
i64 rt_scmp(u64 a, u64 b) { u64 n = SN(a), m = SN(b); int c = memcmp(SP(a), SP(b), n < m ? n : m); return c ? c : (i64)n - (i64)m; }
u64 rt_ssub(u64 s, i64 a, i64 b, i64 line) { i64 n = SN(s); if (a < 0) a += n; if (b < 0) b += n; if (b > n) b = n; if (a < 0) a = 0; (void)line; return b > a ? MK(SP(s) + a, b - a) : 0; }
u64 rt_srep(u64 s, i64 k) { u64 n = SN(s); if (k <= 0 || !n) return 0; if (n * k >> 29) rt_trap(3); u64 p = newstr(n * k); for (i64 i = 0; i < k; i++) copy((u8 *)p + i * n, SP(s), n); return MK(p, n * k); }
u64 rt_chr(i64 c) { u64 p = newstr(1); *(u8 *)p = c; return MK(p, 1); }
static u8 *sw, *swe;                                                /* string building: redirect the writers into T */
void rt_sbegin(void) { sw = w; swe = we; w = (u8 *)hp; we = (u8 *)PB; }
u64 rt_send(void) { u64 p = hp, n = (u64)w - p; hp = (u64)w; w = sw; we = swe; return MK(p, n); }
HOT i64 scan(const u8 *p, u64 n, u8 c) {                             /* position of byte c or n */
  u64 i = 0, k = 0x0101010101010101ULL * c; for (; i + 8 <= n; i += 8) { u64 x; __builtin_memcpy(&x, p + i, 8); x ^= k; x = (x - 0x0101010101010101ULL) & ~x & 0x8080808080808080ULL; if (x) return i + (__builtin_ctzll(x) >> 3); } for (; i < n; i++) if (p[i] == c) return i; return n; }
i64 rt_find(u64 s, u64 t, i64 from) { i64 n = SN(s), m = SN(t); const u8 *p = SP(s), *q = SP(t); if (from < 0) from = 0; if (!m) return from <= n ? from : -1;
  while (from + m <= n) { from += scan(p + from, n - m + 1 - from, *q); if (from + m > n) return -1; if (!memcmp(p + from, q, m)) return from; from++; } return -1; }
u64 rt_replace(u64 s, u64 a, u64 b) { if (!SN(a)) return s; i64 i = 0, k = rt_find(s, a, 0); if (k < 0) return s; rt_sbegin(); do { rt_puts(MK(SP(s) + i, k - i)); rt_puts(b); i = k + SN(a); } while ((k = rt_find(s, a, i)) >= 0); rt_puts(MK(SP(s) + i, SN(s) - i)); return rt_send(); }
HOT int ws(u8 c) { return c <= 32; }
u64 rt_trim(u64 s) { u8 *p = SP(s); u64 n = SN(s); while (n && ws(*p)) p++, n--; while (n && ws(p[n - 1])) n--; return MK(p, n); }
u64 rt_case(u64 s, int up) { u64 n = SN(s), p = newstr(n); u8 *q = SP(s); for (u64 i = 0; i < n; i++) { u8 c = q[i]; ((u8 *)p)[i] = up ? c - ((u8)(c - 'a') < 26) * 32 : c + ((u8)(c - 'A') < 26) * 32; } return MK(p, n); }
_Bool rt_starts(u64 s, u64 t) { return SN(s) >= SN(t) && !memcmp(SP(s), SP(t), SN(t)); }
_Bool rt_ends(u64 s, u64 t) { return SN(s) >= SN(t) && !memcmp(SP(s) + SN(s) - SN(t), SP(t), SN(t)); }
u64 rt_srev(u64 s) { u64 n = SN(s), p = newstr(n); for (u64 i = 0; i < n; i++) ((u8 *)p)[i] = SP(s)[n - 1 - i]; return MK(p, n); }
u32 rt_split(u64 s, u64 t) { s = rt_own(s); align(); u8 *p = SP(s); i64 n = SN(s), m = SN(t); u32 h = rt_list(0, 8); L *l = LH(h);       /* pieces share the text; without separator: split at whitespace */
#define PUT(x) { if (l->n == l->c) rt_grow(h, l->n + 1, 8); ((u64 *)A(l->d))[l->n++] = x; }
  if (!m) { i64 i = 0; for (;;) { while (i < n && ws(p[i])) i++; if (i >= n) return h; i64 j = i; while (i < n && !ws(p[i])) i++; PUT(MK(p + j, i - j)) } }
  i64 i = 0; for (;;) { i64 k = m == 1 ? i + scan(p + i, n - i, *SP(t)) : rt_find(s, t, i); if (k < 0 || k >= n) break; PUT(MK(p + i, k - i)) i = k + m; } PUT(MK(p + i, n - i)) return h; }
u64 rt_join(u32 h, u64 t) { L *l = LH(h); u64 *e = (u64 *)A(l->d); rt_sbegin(); for (u32 i = 0; i < l->n; i++) { if (i) rt_puts(t); rt_puts(e[i]); } return rt_send(); }
u64 rt_bytes(u32 h, u64 es) { L *l = LH(h); u64 n = l->n, p = newstr(n); u8 *d = A(l->d); if (es == 1) memcpy((u8 *)p, d, n); else for (u64 i = 0; i < n; i++) ((u8 *)p)[i] = d[i * es]; return MK(p, n); }
void rt_align(void) { align(); }

/* ---- numbers from text; malformed input is an error, never a guess */
i64 rt_int(u64 s, i64 line, _Bool hasdef, i64 def) { s = rt_trim(s); u8 *p = SP(s), *e = p + SN(s); int neg = p < e && *p == '-'; if (p < e && (*p == '-' || *p == '+')) p++; u64 v = 0; if (p == e) goto bad;
  for (; p < e; p++) { u32 d = *p - '0'; if (d > 9) goto bad; if (__builtin_expect(v > 922337203685477580ULL, 0)) goto bad; v = v * 10 + d; } if (v > 9223372036854775807ULL + neg) goto bad; return neg ? -v : v;
bad: if (hasdef) return def; rt_trap(line << 4 | 1); }
static const double p10[23] = {1e0, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18, 1e19, 1e20, 1e21, 1e22};
/* small natural numbers for the exact slow paths of float conversion */
typedef struct { int n; u32 d[80]; } Big;
COLD static void bmul(Big *b, u32 m, u32 c) { u64 k = c; for (int i = 0; i < b->n; i++) { k += (u64)b->d[i] * m; b->d[i] = k; k >>= 32; } if (k) b->d[b->n++] = k; }
COLD static void bshl(Big *b, int s) { int q = s >> 5; s &= 31; u32 k = 0; for (int i = 0; i < b->n; i++) { u32 x = b->d[i]; b->d[i] = x << s | k; k = s ? x >> (32 - s) : 0; } if (k) b->d[b->n++] = k; if (q && b->n) { for (int i = b->n; i--;) b->d[i + q] = b->d[i]; for (int i = 0; i < q; i++) b->d[i] = 0; b->n += q; } }
COLD static int bcmp3(const Big *a, const Big *b) { if (a->n != b->n) return a->n < b->n ? -1 : 1; for (int i = a->n; i--;) if (a->d[i] != b->d[i]) return a->d[i] < b->d[i] ? -1 : 1; return 0; }
COLD static void bsub(Big *a, const Big *b) { i64 k = 0; for (int i = 0; i < a->n; i++) { k += (i64)a->d[i] - (i < b->n ? b->d[i] : 0); a->d[i] = k; k >>= 32; } while (a->n && !a->d[a->n - 1]) a->n--; }
COLD static void bpow(Big *b, int e) { for (; e >= 9; e -= 9) bmul(b, 1000000000, 0); while (e-- > 0) bmul(b, 10, 0); }
COLD static double exactd(u64 m, int e10) {                            /* m * 10^e10 correctly rounded */
  if (!m || e10 < -345) return 0; if (e10 > 310) return __builtin_inf(); Big a = {2, {m, m >> 32}}, b = {1, {1}}; if (!a.d[1]) a.n = 1; if (e10 >= 0) bpow(&a, e10); else bpow(&b, -e10);
  int la = a.n * 32 - __builtin_clz(a.d[a.n - 1]), lb = b.n * 32 - __builtin_clz(b.d[b.n - 1]), s = 54 - (la - lb); if (s > 1075) s = 1075; if (s > 0) bshl(&a, s); else bshl(&b, -s);   /* quotient gets 54 or 55 bits */
  u64 q = 0; int k = a.n * 32 - __builtin_clz(a.d[a.n - 1]) - (b.n * 32 - __builtin_clz(b.d[b.n - 1])); if (k < 0) k = 0; bshl(&b, k); for (; k >= 0; k--) { q <<= 1; if (bcmp3(&a, &b) >= 0) { bsub(&a, &b); q |= 1; } for (int i = 0; i < b.n; i++) b.d[i] = b.d[i] >> 1 | (i + 1 < b.n ? b.d[i + 1] << 31 : 0); while (b.n && !b.d[b.n - 1]) b.n--; }
  int x = -s, l = 64 - __builtin_clzll(q | 1), drop = l - 53; if (x + drop < -1074) drop = -1074 - x; if (drop > 0) { u64 r = q & ((1ULL << drop) - 1), hlf = 1ULL << (drop - 1); q >>= drop; x += drop; if (r > hlf || r == hlf && (a.n || q & 1)) q++; }
  double r = (double)q; while (x > 1000) r *= 0x1p1000, x -= 1000; if (x < -1000) { r *= 0x1p-52; x += 52; union { u64 u; double d; } t = {(u64)(x + 1074) < 52 ? 1ULL << (x + 1074) : (u64)(x + 1023) << 52}; return q * t.d * (x < -1022 ? 0x1p-52 : 0x1p-52); } union { u64 u; double d; } t = {(u64)(x + 1023) << 52}; return r * t.d; }
static const u64 t10[20] = {1ULL, 10ULL, 100ULL, 1000ULL, 10000ULL, 100000ULL, 1000000ULL, 10000000ULL, 100000000ULL, 1000000000ULL, 10000000000ULL, 100000000000ULL, 1000000000000ULL, 10000000000000ULL, 100000000000000ULL, 1000000000000000ULL, 10000000000000000ULL, 100000000000000000ULL, 1000000000000000000ULL, 10000000000000000000ULL};
/* m / 10^k for up to 19 digits, correctly rounded: 64 bit quotient plus the information whether anything is left */
static double quot(u64 m, int k) {
#if defined(__x86_64__)
  int a = __builtin_clzll(m), b = __builtin_clzll(t10[k]); u64 x = m << a, d = t10[k] << b, q, r; __asm__("divq %4" : "=a"(q), "=d"(r) : "a"(x << 63), "d"(x >> 1), "r"(d) : "cc");
  int l = 11 - __builtin_clzll(q), e = b - a - 63; u64 lowb = q & ((1ULL << l) - 1), h = 1ULL << (l - 1); q >>= l; if (lowb > h || lowb == h && (r || q & 1)) q++; union { u64 u; double d; } t = {(u64)(e + l + 1023) << 52}; return (double)q * t.d;
#else
  return exactd(m, -k);
#endif
}
#ifndef SMALL
/* 5^(16k) for k = -23..21, rounded to 64 bits, top bit set */
static const u64 p5[45] = {13322153209170430825ULL, 14790561230404931453ULL, 16420821625123739832ULL, 18230774251475056849ULL, 10120112665365530918ULL, 11235582092889474423ULL, 12474001934591998823ULL, 13848924157002783034ULL, 15375394465392026071ULL, 17070116948172426942ULL, 9475818434452569184ULL, 10520271803096747014ULL, 11679847981112819760ULL, 12967236152753102995ULL, 14396524142538228425ULL, 15983352577617880225ULL, 17745086042373215101ULL, 9850501549098619803ULL, 10936253623915059622ULL, 12141680576410806693ULL, 13479973333575319897ULL, 14965776766268445882ULL, 16615349947311448411ULL, 9223372036854775808ULL, 10240000000000000000ULL, 11368683772161602974ULL, 12621774483536188887ULL, 14012984643248170709ULL, 15557538194652854268ULL, 17272337110188889251ULL, 9588073174409622174ULL, 10644899600020376800ULL, 11818212630765741799ULL, 13120851772591970218ULL, 14567071740625403795ULL, 16172698447808779627ULL, 17955302187076837702ULL, 9967194951097567536ULL, 11065809325636130662ULL, 12285516299433008782ULL, 13639663065038175362ULL, 15143067982934716300ULL, 16812182738118149117ULL, 9332636185032188790ULL, 10361307573072618726ULL};
/* m * 10^ex with 64 bit arithmetic.  The product is off by less than 8 units of its last place; when that could change the rounding, -1 is returned */
static double nearly(u64 m, int ex) { if (!m || ex < -326 || ex > 310) return -1; int k = ex >> 4, r = ex & 15, lz = __builtin_clzll(m); u64 f = 1, w = m << lz; for (int i = 0; i < r; i++) f *= 5;
  int lf = __builtin_clzll(f); __uint128_t q = (__uint128_t)p5[k + 23] * (f << lf); u64 p = q >> 64; int e = (int)((long)(k * 16) * 1217359 >> 19) - 63 + 64 - lf; if (!(p >> 63)) p = (u64)(q >> 63), e--;
  q = (__uint128_t)p * w; u64 h = q >> 64; e += 64 - lz; if (!(h >> 63)) h = (u64)(q >> 63), e--; u64 low = h & 2047; if (low - 1016 <= 16) return -1; h = (h >> 11) + (low >> 10); e += ex + 11; if (h >> 53) h >>= 1, e++;
  int be = e + 52 + 1023; if (be < 1 || be > 2046) return -1; union { u64 u; double d; } v = {(u64)be << 52 | (h & ((1ULL << 52) - 1))}; return v.d; }
#endif
double rt_float(u64 s, i64 line) { s = rt_trim(s); u8 *p = SP(s), *e = p + SN(s); int neg = p < e && *p == '-', nd = 0, ex = 0, any = 0; if (p < e && (*p == '-' || *p == '+')) p++; u64 m = 0;
  for (; p < e && (u8)(*p - '0') < 10; p++) { any = 1; if (nd < 19) { m = m * 10 + *p - '0'; nd += m != 0; } else ex++; }
  if (p < e && *p == '.') for (p++; p < e && (u8)(*p - '0') < 10; p++) { any = 1; if (nd < 19) { m = m * 10 + *p - '0'; nd += m != 0; ex--; } }
  if (!any) goto bad; if (p < e && (*p | 32) == 'e') { p++; int n = p < e && *p == '-', x = 0; if (p < e && (*p == '-' || *p == '+')) p++; if (p == e) goto bad; for (; p < e && (u8)(*p - '0') < 10; p++) if (x < 9999) x = x * 10 + *p - '0'; ex += n ? -x : x; }
  if (p != e) goto bad; double r; if (m < 1ULL << 53 && ex >= -22 && ex <= 22) r = ex < 0 ? (double)m / p10[-ex] : (double)m * p10[ex]; else r = m && ex < 0 && ex >= -19 ? quot(m, -ex) : 
#ifndef SMALL
    (r = nearly(m, ex)) >= 0 ? r :
#endif
    exactd(m, ex); return neg ? -r : r;
bad: rt_trap(line << 4 | 1); }

/* ---- floats to text: shortest digits that read back exactly */
HOT u64 dbits(double x) { u64 u; __builtin_memcpy(&u, &x, 8); return u; }
COLD static int special(double x) { if (x != x) { rt_puts(MK("NaN", 3)); return 1; } if (x - x != 0) { rt_puts(x < 0 ? MK("-inf", 4) : MK("inf", 3)); return 1; } return 0; }
COLD static int slowdigits(double x, u8 *o, int *dexp) {               /* 17 exact digits, then shortened while the value survives */
  u64 u = dbits(x), m = u & ((1ULL << 52) - 1); int e = u >> 52 & 2047; if (e) m |= 1ULL << 52; else e = 1; e -= 1075; int k = (int)((e + 52) * 0.30103) - 19; if (e == -1074) k = -342;
  for (;; k++) { Big a = {2, {m, m >> 32}}, b = {1, {1}}; if (!a.d[1]) a.n = 1; if (e > 0) bshl(&a, e); else bshl(&b, -e); if (k > 0) bpow(&b, k); else bpow(&a, -k); u64 q = 0; int s = a.n * 32 - __builtin_clz(a.d[a.n - 1]) - (b.n * 32 - __builtin_clz(b.d[b.n - 1])); if (s < 0) s = 0; if (s > 62) continue;
    Big c = b; bshl(&c, s); for (; s >= 0; s--) { q <<= 1; if (bcmp3(&a, &c) >= 0) { bsub(&a, &c); q |= 1; } for (int i = 0; i < c.n; i++) c.d[i] = c.d[i] >> 1 | (i + 1 < c.n ? c.d[i + 1] << 31 : 0); while (c.n && !c.d[c.n - 1]) c.n--; }
    if (q >= 100000000000000000ULL) continue; bshl(&a, 1); int r = bcmp3(&a, &b); if (r > 0 || r == 0 && q & 1) q++;
    u64 best = q; int bk = k; for (u64 t = 10; t <= q; t *= 10) { u64 v = q / t, up = q % t * 2 >= t; int e2 = k; for (u64 z = t; z > 1; z /= 10) e2++; if (exactd(v + up, e2) == x) best = v + up; else if (exactd(v + !up, e2) == x) best = v + !up; else break; bk = e2; }
    q = best; k = bk;
    while (q % 10 == 0) q /= 10, k++; *dexp = k; u8 *p = digits(o + 24, q); int n = o + 24 - p; memmove(o, p, n); return n; } }
/* 128 bit shifts without compiler library calls */
HOT __uint128_t sl(__uint128_t x, int n) { u64 l = x, h = x >> 64; if (n >= 64) h = l << (n & 63), l = 0; else if (n) h = h << n | l >> (64 - n), l <<= n; return (__uint128_t)h << 64 | l; }
HOT u64 sr(__uint128_t x, int n) { u64 l = x, h = x >> 64; return n >= 64 ? h >> (n & 63) : n ? h << (64 - n) | l >> n : l; }
/* shortest digits for ordinary magnitudes with exact 128 bit integers; 0 = not applicable */
static int middigits(double x, u8 *o, int *dexp) { u64 u = dbits(x), m = (u & ((1ULL << 52) - 1)) | 1ULL << 52; int sh = 1075 - (int)(u >> 52), k = 16; if (x < 1e-2 || x >= 1e15 || m == 1ULL << 52) return 0; while (k > 0 && x >= p10[17 - k]) k--; if (x < 1) { k = 17; if (x < 0.1) k = 18; }
  __uint128_t n = (__uint128_t)m * t10[k], half = sl(1, sh - 1), rest = n & (sl(1, sh) - 1); u64 f = sr(n, sh), best = f + (rest > half || rest == half && f & 1); __uint128_t two = n << 1;
  for (u64 t = 10; t <= f; t *= 10) { u64 lo = f / t * t, r = f - lo; int up = r > t / 2 || r == t / 2 && (rest || lo / t & 1), ok = 0; for (int i = 0; i < 2 && !ok; i++, up = !up) { u64 v = lo + (up ? t : 0); __uint128_t w2 = sl(v, sh + 1), d = w2 > two ? w2 - two : two - w2; if (d < t10[k]) best = v, ok = 1; } if (!ok) break; }
  int e = -k; while (best % 10 == 0) best /= 10, e++; u8 *p = digits(o + 24, best); int c = o + 24 - p; memmove(o, p, c); *dexp = e; return c; }
void rt_flt(double x) { if (__builtin_expect(x - x != 0, 0)) { special(x); return; } room(400); if (dbits(x) >> 63) { *w++ = '-'; x = -x; }
  if (x < 1e15) { u64 i = (u64)x; if ((double)i == x) { rt_num(i); return; }                        /* few decimals: exact integer test */
    for (int k = 1; k <= 17; k++) { double y = x * p10[k]; if (y >= 1e15) break; u64 r = (u64)(y + 0.5); if ((double)r / p10[k] == x) { u8 b[24], *e = b + 24, *p = digits(e, r); int n = e - p; if (n <= k) { *w++ = '0'; *w++ = '.'; for (int j = n; j < k; j++) *w++ = '0'; copy(w, p, n); w += n; } else { copy(w, p, n - k); w += n - k; *w++ = '.'; copy(w, e - k, k); w += k; } return; } } }
  u8 b[32]; int e, n = 0;
#ifndef SMALL
  n = middigits(x, b, &e);
#endif
  if (!n) n = slowdigits(x, b, &e); if (e >= 0) { copy(w, b, n); w += n; while (e--) *w++ = '0'; return; } int pt = n + e; if (pt <= 0) { *w++ = '0'; *w++ = '.'; while (pt++ < 0) *w++ = '0'; copy(w, b, n); w += n; return; } copy(w, b, pt); w += pt; *w++ = '.'; copy(w, b + pt, n - pt); w += n - pt; }
COLD static void fixbig(double x, int p) {                             /* exact fixed notation for huge values or halfway cases */
  u64 u = dbits(x), m = u & ((1ULL << 52) - 1); int e = u >> 52 & 2047; if (e) m |= 1ULL << 52; else e = 1; e -= 1075; Big a = {2, {m, m >> 32}}; while (a.n && !a.d[a.n - 1]) a.n--; bpow(&a, p); if (e > 0) bshl(&a, e);
  else { int s = -e, q = s >> 5, r = s & 31, half = 0, rest = 0; if (s) { int h = s - 1; if (h >> 5 < a.n) { half = a.d[h >> 5] >> (h & 31) & 1; rest = (a.d[h >> 5] & ((1u << (h & 31)) - 1)) != 0; for (int i = 0; i < h >> 5; i++) rest |= a.d[i] != 0; } }
    for (int i = 0; i < a.n; i++) { u32 lo = i + q < a.n ? a.d[i + q] : 0, hi = i + q + 1 < a.n ? a.d[i + q + 1] : 0; a.d[i] = r ? lo >> r | hi << (32 - r) : lo; } while (a.n && !a.d[a.n - 1]) a.n--; if (half && (rest || a.n && a.d[0] & 1)) { if (!a.n) { a.n = 1; a.d[0] = 1; } else { int i = 0; while (i < a.n && !++a.d[i]) i++; if (i == a.n) a.d[a.n++] = 1; } } }
  u8 b[400], *o = b + 400; int c = 0; while (a.n || c <= p) { u64 k = 0; for (int i = a.n; i--;) { k = k << 32 | a.d[i]; a.d[i] = k / 10; k %= 10; } while (a.n && !a.d[a.n - 1]) a.n--; if (c == p && p) *--o = '.'; *--o = '0' + k; c++; } raw(o, b + 400 - o); }
void rt_fix(double x, i64 p, i64 width) { if (__builtin_expect(x - x != 0, 0)) { special(x); return; } u8 *s0 = w; if (width) { rt_sbegin(); } (void)s0;
  if (dbits(x) >> 63) { rt_char('-'); x = -x; }
  if (p <= 15 && x < 9e15) { u64 i = (u64)x; double f = (x - (double)i) * p10[p]; u64 r = (u64)f; double d = f - (double)r - 0.5; if (d > -1e-4 && d < 1e-4 || x * p10[p] > 9e15 && p > 9) fixbig(x, p); else { r += d > 0; if ((double)r >= p10[p]) r = 0, i++; rt_num(i); if (p) { room(24); *w++ = '.'; for (int k = p - 1; k >= 0; k--) { w[k] = '0' + r % 10; r /= 10; } w += p; } } }
  else fixbig(x, p);
  if (width) { u64 s = rt_send(); rt_strw(s, width, 0); } }

/* String keys take three words: their first 16 bytes and the string itself, so that short keys are found without touching their text. */
/* ---- maps: open addressing, entries {key, value} inline, an all zero key marks a free slot; slot number mask+1 holds the real zero key.
   Slots form groups of four (one cache line for the usual 16 byte entries).  A key lives in the first group from its home group on that had room,
   and integer keys are compared with a whole group without branching, so that cache misses of neighbouring operations overlap. */
typedef struct { u32 d, n, mask, z; } M;                             /* z: entry size in bytes; the top bit of n says that the zero key exists */
#define MH(h) ((M *)A(h))
#define Z0 0x80000000u
HOT u64 mix(u64 a, u64 b) { __uint128_t r = (__uint128_t)a * b; return (u64)r ^ (u64)(r >> 64); }
HOT u64 ld(const u8 *p, u64 n) { if (n >= 8) return *(const u64 *)p; u64 v = 0; if (n >= 4) { u32 a = *(const u32 *)p, b = *(const u32 *)(p + n - 4); return (u64)a << 32 | b; } if (n) v = p[0] | (u64)p[n >> 1] << 8 | (u64)p[n - 1] << 16; return v; }
static const u64 low[17][2] = {{0,0},{0xff,0},{0xffff,0},{0xffffff,0},{0xffffffff,0},{0xffffffffff,0},{0xffffffffffff,0},{0xffffffffffffff,0},{~0ULL,0},{~0ULL,0xff},{~0ULL,0xffff},{~0ULL,0xffffff},{~0ULL,0xffffffff},{~0ULL,0xffffffffff},{~0ULL,0xffffffffffff},{~0ULL,0xffffffffffffff},{~0ULL,~0ULL}};
/* strings of up to 16 bytes are read as two masked words; reading past their end stays inside mapped memory */
HOT u64 hstr(u64 s) { if (LIKELY(SN(s) <= 16)) { const u64 *q = (const u64 *)SP(s), *l = low[SN(s)]; return mix((q[0] & l[0]) ^ 0xA0761D6478BD642FULL, (q[1] & l[1]) ^ 0xE7037ED1A0B428DBULL ^ SN(s)); }
  const u8 *p = SP(s); u64 n = SN(s), h = n * 0x9E3779B97F4A7C15ULL; while (n > 16) { h = mix(h ^ *(const u64 *)p, 0xA0761D6478BD642FULL ^ *(const u64 *)(p + 8)); p += 16; n -= 16; } if (n > 8) return mix(h ^ *(const u64 *)p, 0xE7037ED1A0B428DBULL ^ *(const u64 *)(p + n - 8)); return mix(h ^ ld(p, n), 0xE7037ED1A0B428DBULL); }
/* key kinds: 0 int, 1 string, k>=2: tuple of k-1 plain words behind a pointer */
HOT u64 hkey(u64 k, int kind) { if (kind == 0) return k * 0x9E3779B97F4A7C15ULL; if (kind == 1) return hstr(k); u64 h = 0x9E3779B97F4A7C15ULL; const u64 *p = (const u64 *)k; for (int i = 0; i < kind - 1; i++) h = mix(h ^ p[i], 0xE7037ED1A0B428DBULL); return h; }
HOT int same(const u64 *e, u64 k, int kind) { if (kind == 0) return *e == k; if (kind == 1) { u64 n = SN(k), f = n < 16 ? n : 16; const u64 *q = (const u64 *)SP(k), *l = low[f]; if (((q[0] & l[0]) ^ e[0]) | ((q[1] & l[1]) ^ e[1]) | (SN(e[2]) ^ n)) return 0; return LIKELY(n <= 16) || rt_seq(e[2], k); } if (kind == 1) { if (SN(*e) != SN(k)) return 0; if (LIKELY(SN(k) <= 16)) { const u64 *p = (const u64 *)SP(*e), *q = (const u64 *)SP(k), *l = low[SN(k)]; return !((p[0] ^ q[0]) & l[0] | (p[1] ^ q[1]) & l[1]); } return rt_seq(*e, k); } const u64 *p = (const u64 *)k; for (int i = 0; i < kind - 1; i++) if (e[i] != p[i]) return 0; return 1; }
#define KW(kind) ((kind) == 0 ? 1 : (kind) == 1 ? 3 : (kind) - 1)
#define KEYAT(e, kind) ((kind) == 0 ? (e)[0] : (kind) == 1 ? (e)[2] : (u64)(e))
HOT int isz(const u64 *k, int kind) { if (kind == 1) return !k[2]; u64 x = 0; for (int i = 0; i < KW(kind); i++) x |= k[i]; return !x; }
HOT u64 kfirst(u64 k, int kind) { return kind == 0 ? !k : kind == 1 ? !SN(k) : isz((const u64 *)k, kind); }
u32 rt_map(void) { u64 p = talloc(16); M *m = (M *)p; m->d = m->n = m->mask = m->z = 0; return p >> 3; }
#define SLOT(m, i) ((u64 *)(A((m)->d) + (u64)(i) * (es * 8)))
#define HOME(h, mask) ((h) >> (32 + __builtin_clz(mask)) & ~3ULL)                          /* first slot of the home group */
#define ZERO(k) __builtin_expect(kfirst(k, kind), 0)
#define EXACT(h, mask) ((h) >> (32 + __builtin_clz(mask)))                               /* preferred slot inside it */
#define G4(X) for (int g = 0; g < 4; g++, e += es) { X }
static const u64 none[16];
/* bit g set: key of slot g equals k */
HOT u32 geq(const u64 *e, u64 k, u64 es) {
#if defined(__AVX512F__)
  if (es == 2) return __builtin_ia32_cmpq512_mask(*(const __m512i *)e, _mm512_set1_epi64(k), 0, 0xff) & 0x55;
#elif defined(__AVX2__)
  if (es == 2) { __m256i q = _mm256_set1_epi64x(k); return (_mm256_movemask_pd((__m256d)_mm256_cmpeq_epi64(*(const __m256i *)e, q)) | _mm256_movemask_pd((__m256d)_mm256_cmpeq_epi64(*(const __m256i *)(e + 4), q)) << 4) & 0x55; }
#endif
  return (e[0] == k) | (e[es] == k) << 2 | (e[2 * es] == k) << 4 | (e[3 * es] == k) << 6; }
HOT u64 *mfind(const M *m, u64 k, u64 h, int kind, u64 es) { if (kind == 1) { u64 *e = SLOT(m, EXACT(h, m->mask)); if (LIKELY(same(e, k, 1))) return e; }
  if (kind == 0 && m->mask < 4096) { u64 *e = SLOT(m, EXACT(h, m->mask)); if (LIKELY(*e == k)) return e; }
  for (u32 i = HOME(h, m->mask);; i = (i + 4) & m->mask) { u64 *e = SLOT(m, i);
    if (kind == 0) { u32 r = geq(e, k, es); if (LIKELY(r)) return e + (__builtin_ctz(r) >> 1) * es; if (LIKELY(geq(e, 0, es))) return 0; }
    else { int f = 0; G4(if (isz(e, kind)) f = 1; else if (same(e, k, kind)) return e;) if (f) return 0; } } }
HOT u64 *mfree(const M *m, u64 h, int kind, u64 es) { for (u32 i = HOME(h, m->mask);; i = (i + 4) & m->mask) { u64 *e = SLOT(m, EXACT(h, m->mask)); if (i == HOME(h, m->mask) && isz(e, kind)) return e; e = SLOT(m, i); if (kind == 0 && es == 2) { u32 r = geq(e, 0, 2); if (LIKELY(r)) return e + __builtin_ctz(r); continue; } G4(if (isz(e, kind)) return e;) } }
HOT void grow_(u32 h, int kind, u64 es) { M *m = MH(h), o = *m; if ((u64)m == (u64)rt_empty) rt_trap(4); u32 on = o.d ? o.mask + 1 : 0, nn = on ? on * 2 : 8; u64 b = ((u64)nn + 1) * es * 8 + 56; int young = (u64)h << 3 >= rt_rm && rt_rm; u64 p = young ? talloc(b) : palloc(b);
  if (young ? p < hw : 1) memset((u8 *)p, 0, b); m->d = ((p + 63) & ~63ULL) >> 3; m->mask = nn - 1; m->z = es * 8; if (on) { for (u32 i = 0; i < on; i++) { u64 *e = SLOT(&o, i); if (isz(e, kind)) continue; u64 *q = mfree(m, hkey(KEYAT(e, kind), kind), kind, es); for (u64 a = 0; a < es; a++) q[a] = e[a]; }
    u64 *e = SLOT(&o, on), *q = SLOT(m, nn); for (u64 a = 0; a < es; a++) q[a] = e[a]; if (!young) pfree((u64)o.d << 3, ((u64)on + 1) * es * 8); } if (!young) owns(h, (u64)m->d << 3); }
/* everything that is not a hit in the home slot: probe, insert, grow */
HOT u64 ref_(u32 h, u64 k, int kind, u64 es) { M *m = MH(h); if (!m->d) grow_(h, kind, es); if (ZERO(k)) { if (!(m->n & Z0)) m->n += Z0 + 1; return (u64)(SLOT(m, m->mask + 1) + KW(kind)); }
  u64 hs = hkey(k, kind), *e = mfind(m, k, hs, kind, es); if (LIKELY(e)) return (u64)(e + KW(kind)); if ((m->n & ~Z0) >= (m->mask + 1) / 4 * 3) grow_(h, kind, es);
  e = mfree(m, hs, kind, es); if (kind == 0) *e = k; else if (kind == 1) { u64 n = SN(k), f = n < 16 ? n : 16; const u64 *q = (const u64 *)SP(k), *l = low[f]; e[0] = q[0] & l[0]; e[1] = q[1] & l[1]; e[2] = rt_kin(h, k); } else for (int a = 0; a < kind - 1; a++) e[a] = ((u64 *)k)[a]; m->n++; return (u64)(e + KW(kind)); }
HOT u64 get_(u32 h, u64 k, int kind, u64 es) { M *m = MH(h); if (!m->n) return 0; u64 *e = ZERO(k) ? m->n & Z0 ? SLOT(m, m->mask + 1) : 0 : mfind(m, k, hkey(k, kind), kind, es); return e ? (u64)(e + KW(kind)) : 0; }
/* the common shapes get their own compact copies: integer or string key, one word of value */
NI static u64 ref_i(u32 h, u64 k) { return ref_(h, k, 0, 2); }
NI static u64 ref_s(u32 h, u64 k) { return ref_(h, k, 1, 4); }
NI static u64 ref_g(u32 h, u64 k, int kind, u64 es) { return ref_(h, k, kind, es); }
NI static u64 get_s(u32 h, u64 k) { return get_(h, k, 1, 4); }
NI static u64 get_i(u32 h, u64 k) { return get_(h, k, 0, 2); }
NI static u64 get_g(u32 h, u64 k, int kind, u64 es) { return get_(h, k, kind, es); }
#ifdef SMALL
#define ref_i(h, k) ref_g(h, k, 0, 2)
#define ref_s(h, k) ref_g(h, k, 1, 4)
#define get_i(h, k) get_g(h, k, 0, 2)
#define get_s(h, k) get_g(h, k, 1, 4)
#endif
/* address of the value; missing keys are inserted with a zero value */
INL u64 rt_mref(u32 h, u64 k, i64 kind, i64 es) { if (kind == 0 && es == 2) { M *m = MH(h); if (LIKELY(m->d != 0 && k)) { u64 h1 = k * 0x9E3779B97F4A7C15ULL, *e; if (m->mask < 4096) { e = SLOT(m, EXACT(h1, m->mask)); if (LIKELY(*e == k)) return (u64)(e + 1); }     /* small tables: the branch predicts well */
  e = SLOT(m, HOME(h1, m->mask)); u32 r = geq(e, k, 2); if (LIKELY(r)) return (u64)(e + __builtin_ctz(r) + 1); } return ref_i(h, k); } return kind == 1 && es == 4 ? ref_s(h, k) : ref_g(h, k, kind, es); }
HOT u64 find(u32 h, u64 k, i64 kind, i64 es) { return kind == 0 && es == 2 ? get_i(h, k) : kind == 1 && es == 4 ? get_s(h, k) : get_g(h, k, kind, es); }
/* address of the value, or of zeros */
INL u64 rt_mget(u32 h, u64 k, i64 kind, i64 es) { u64 e = find(h, k, kind, es); return e ? e : (u64)none; }
INL _Bool rt_mhas(u32 h, u64 k, i64 kind, i64 es) { return find(h, k, kind, es) != 0; }
HOT int hasroom(const u64 *e, int kind, u64 es) { if (kind == 0) return geq(e, 0, es) != 0; int f = 0; G4(f |= isz(e, kind);) return f; }
HOT void del_(u32 h, u64 k, int kind, u64 es) { M *m = MH(h); if (!m->n) return; u64 *e; if (ZERO(k)) { if (m->n & Z0) { e = SLOT(m, m->mask + 1); for (u64 a = 0; a < es; a++) e[a] = 0; m->n -= Z0 + 1; } return; } e = mfind(m, k, hkey(k, kind), kind, es); if (!e) return;
  u32 mask = m->mask, i = ((u8 *)e - A(m->d)) / (es * 8);
  for (u32 j;;) { if (LIKELY(hasroom(SLOT(m, i & ~3u), kind, es))) break;                /* no key was pushed past a group with room */
    u32 at = ~0u; for (j = ((i & ~3u) + 4) & mask;; j = (j + 4) & mask) { int room = 0; for (u32 g = j; g < j + 4; g++) { u64 *q = SLOT(m, g); if (isz(q, kind)) { room = 1; continue; } u32 home = HOME(hkey(KEYAT(q, kind), kind), mask); if (((j - home) & mask) >= ((j - (i & ~3u)) & mask)) { at = g; break; } } if (at != ~0u || room) break; }
    if (at == ~0u) break; u64 *t = SLOT(m, i), *q = SLOT(m, at); for (u64 a = 0; a < es; a++) t[a] = q[a]; i = at; }
  e = SLOT(m, i); for (u64 a = 0; a < es; a++) e[a] = 0; m->n--; }
NI static void del_i(u32 h, u64 k) { del_(h, k, 0, 2); }
NI static void del_s(u32 h, u64 k) { del_(h, k, 1, 4); }
NI static void del_g(u32 h, u64 k, int kind, u64 es) { del_(h, k, kind, es); }
#ifdef SMALL
#define del_i(h, k) del_g(h, k, 0, 2)
#define del_s(h, k) del_g(h, k, 1, 4)
#endif
INL void rt_mdel(u32 h, u64 k, i64 kind, i64 es) { if (kind == 0 && es == 2) del_i(h, k); else if (kind == 1 && es == 4) del_s(h, k); else del_g(h, k, kind, es); }
/* iteration: first occupied slot at or after i, or -1 */
i64 rt_mnext(u32 h, i64 i, i64 kind, i64 es) { M *m = MH(h); if (!m->d) return -1; for (; i <= m->mask; i++) if (!isz(SLOT(m, i), kind)) return i; return i == (i64)m->mask + 1 && m->n & Z0 ? i : -1; }
/* occupied slots of the next 64, as bits, and where to continue; no bits: finished.  Loops then follow the bits, so that a gap costs no branch */
typedef struct { u64 bits, next; } Occ;
HOT Occ occ(const M *m, u64 b, int kind, u64 es) { if (!m->d) return (Occ){0, b}; u64 n = (u64)m->mask + 1; while (b <= n) { u64 r = 0, k = n - b < 64 ? n - b : 64; const u64 *e = SLOT(m, b);
    if (kind == 0 && es == 2 && k >= 4) for (u64 g = 0; g < k; g += 4, e += 8) { u32 q = geq(e, 0, 2); q = (q | q >> 1) & 0x33; r |= (u64)(~(q | q >> 2) & 15) << g; } else for (u64 g = 0; g < k; g++, e += es) r |= (u64)!isz(e, kind) << g;
    if (n - b < 64 && m->n & Z0) r |= 1ULL << (n - b); b += 64; if (r) return (Occ){r, b}; } return (Occ){0, b}; }
NI static Occ occ_i(u32 h, u64 b) { return occ(MH(h), b, 0, 2); }
NI static Occ occ_g(u32 h, u64 b, int kind, u64 es) { return occ(MH(h), b, kind, es); }
INL Occ rt_mocc(u32 h, i64 b, i64 kind, i64 es) { return kind == 0 && es == 2 ? occ_i(h, b) : occ_g(h, b, kind, es); }
void rt_mclear(u32 h) { M *m = MH(h); m->n = 0; if (m->d) memset(A(m->d), 0, ((u64)m->mask + 2) * m->z); }
u32 rt_mcopy(u32 h, i64 es) { M *m = MH(h); u32 g = rt_map(); M *q = MH(g); *q = *m; if (m->d) { u64 b = ((u64)m->mask + 2) * es * 8, p = (talloc(b + 56) + 63) & ~63ULL; memcpy((u8 *)p, A(m->d), b); q->d = p >> 3; } return g; }

/* ---- sorting: stable radix sort of (key, number) pairs; string keys use an 8 byte prefix and settle ties by comparison */
typedef struct { u64 k; u32 i; } KI;
static u32 H[2048];
static KI *radix(KI *a, KI *b, i64 n) { u64 lo = ~0ULL, hi = 0; for (i64 i = 0; i < n; i++) { if (a[i].k < lo) lo = a[i].k; if (a[i].k > hi) hi = a[i].k; } int bits = hi == lo ? 0 : 64 - __builtin_clzll(hi - lo);
  for (int s = 0; s < bits; s += 11) { memset(H, 0, sizeof H); for (i64 i = 0; i < n; i++) H[(a[i].k - lo) >> s & 2047]++; u32 c = 0; for (int i = 0; i < 2048; i++) { u32 x = H[i]; H[i] = c; c += x; } for (i64 i = 0; i < n; i++) b[H[(a[i].k - lo) >> s & 2047]++] = a[i]; KI *t = a; a = b; b = t; } return a; }
static void msort(KI *a, KI *t, i64 n, const u64 *str) {               /* stable merge sort; str: compare full strings */
#define LESS(x, y) (str ? (x.k != y.k ? x.k < y.k : rt_scmp(str[x.i], str[y.i]) < 0) : x.k < y.k)
  if (n <= 12) { for (i64 i = 1; i < n; i++) { KI x = a[i]; i64 j = i; while (j && LESS(x, a[j - 1])) a[j] = a[j - 1], j--; a[j] = x; } return; }
  i64 h = n / 2; msort(a, t, h, str); msort(a + h, t, n - h, str); if (!LESS(a[h], a[h - 1])) return; memcpy(t, a, h * sizeof(KI)); i64 i = 0, j = h, k = 0; while (i < h && j < n) a[k++] = LESS(a[j], t[i]) ? a[j++] : t[i++]; while (i < h) a[k++] = t[i++]; }
/* sorts the permutation p[0..n) by keys ks (word per element, already order preserving unless kind==1) */
void rt_sortby(u64 ks, u32 perm, i64 n, i64 kind) { u32 *p = (u32 *)A(LH(perm)->d); const u64 *k = (const u64 *)ks; u64 save = hp; hp = (hp + 7) & ~7ULL; KI *a = (KI *)talloc(n * sizeof(KI)), *b = (KI *)talloc(n * sizeof(KI));
  for (i64 i = 0; i < n; i++) { u64 x = k[p[i]]; if (kind == 1) { u64 m = SN(x), v = ld(SP(x), 0); v = 0; if (m >= 8) v = __builtin_bswap64(*(u64 *)SP(x)); else for (u64 j = 0; j < 8; j++) v = v << 8 | (j < m ? SP(x)[j] : 0); x = v; } a[i].k = x; a[i].i = p[i]; }
  if (kind == 1 || n < 256) msort(a, b, n, kind == 1 ? k : 0); else a = radix(a, b, n);
  for (i64 i = 0; i < n; i++) p[i] = a[i].i; hiwater(); hp = save; }
#define RAD(T, NAME) static void NAME(T *a, T *b, i64 n, T flip) { T lo = ~(T)0, hi = 0; for (i64 i = 0; i < n; i++) { T k = a[i] ^ flip; lo = k < lo ? k : lo; hi = k > hi ? k : hi; } int bits = hi == lo ? 0 : 64 - __builtin_clzll((u64)(hi - lo)); T *o = a; \
  for (int s = 0; s < bits; s += 11) { memset(H, 0, sizeof H); for (i64 i = 0; i < n; i++) H[(T)((a[i] ^ flip) - lo) >> s & 2047]++; u32 c = 0; for (int i = 0; i < 2048; i++) { u32 x = H[i]; H[i] = c; c += x; } for (i64 i = 0; i < n; i++) { T k = a[i]; b[H[(T)((k ^ flip) - lo) >> s & 2047]++] = k; } T *t = a; a = b; b = t; } if (a != o) memcpy(o, a, n * sizeof(T)); }
RAD(u64, rad64) RAD(u32, rad32)
static int narrow64(i64 *v, i64 n) { i64 lo = v[0], hi = v[0]; for (i64 i = 0; i < n; i++) { lo = v[i] < lo ? v[i] : lo; hi = v[i] > hi ? v[i] : hi; } if ((u64)hi - lo >> 32) return 0; u32 *a = (u32 *)v; for (i64 i = 0; i < n; i++) a[i] = (u32)((u64)v[i] - lo); rad32(a, a + n, n, 0); for (i64 i = n; i--;) v[i] = (i64)((u64)a[i] + lo); return 1; }
static void ins64(i64 *a, i64 n) { for (i64 i = 1; i < n; i++) { i64 k = a[i], j = i; while (j && a[j - 1] > k) a[j] = a[j - 1], j--; a[j] = k; } }
/* in place sort of a plain list; kind 0 int, 2 float, 1 string */
void rt_sort(u32 h, i64 kind, i64 es) { L *l = LH(h); i64 n = l->n; u8 *d = A(l->d); if (n < 2) return; u64 save = hp;
  if (kind == 1) { u32 pm = rt_list(n, 4); u32 *p = (u32 *)A(LH(pm)->d); for (i64 i = 0; i < n; i++) p[i] = i; rt_sortby((u64)d, pm, n, 1); u64 *t = (u64 *)talloc(n * 8), *e = (u64 *)d; for (i64 i = 0; i < n; i++) t[i] = e[p[i]]; memcpy(d, t, n * 8); }
  else if (es == 1) { u32 c[256]; memset(c, 0, sizeof c); for (i64 i = 0; i < n; i++) c[d[i]]++; for (int v = 0; v < 256; v++) while (c[v]--) *d++ = v; }
  else if (es == 2) { u16 *e = (u16 *)d; u32 *c = (u32 *)talloc(65536 * 4); memset(c, 0, 65536 * 4); for (i64 i = 0; i < n; i++) c[e[i]]++; for (int v = 0; v < 65536; v++) while (c[v]--) *e++ = v; }
  else if (es == 4) rad32((u32 *)d, (u32 *)talloc(n * 4), n, kind == 3 ? 1u << 31 : 0);
  else { i64 *a = (i64 *)d; if (kind == 2) for (i64 i = 0; i < n; i++) a[i] ^= (i64)((u64)(a[i] >> 63) >> 1); if (n < 64) ins64(a, n); else if (!narrow64(a, n)) rad64((u64 *)a, (u64 *)talloc(n * 8), n, 1ULL << 63); if (kind == 2) for (i64 i = 0; i < n; i++) a[i] ^= (i64)((u64)(a[i] >> 63) >> 1); }
  hiwater(); hp = save; }

/* ---- input */
static long *argp; static u8 *envend;
i64 rt_argc(void) { return *argp - 1; }
HOT u64 cstr(const u8 *p) { u64 n = 0; while (p[n]) n++; return n; }
u64 rt_argv(i64 i) { u8 *p = (u8 *)argp[i + 2]; u64 n = cstr(p); align(); u64 q = newstr(n); memcpy((u8 *)q, p, n); return MK(q, n); }
u32 rt_args(void) { i64 n = rt_argc(); u32 h = rt_list(n, 8); for (i64 i = 0; i < n; i++) ((u64 *)A(LH(h)->d))[i] = rt_argv(i); align(); return h; }
i64 rt_arg(i64 line) { if (rt_argc() < 1) rt_trap(line << 4 | 6); return rt_int(rt_argv(0), line, 0, 0); }
static u64 slurp(int fd) { u64 p = hp, n = 0; for (;;) { long r = sys(READ, fd, p + n, 1 << 24, 0, 0, 0); if (r <= 0) break; n += r; if (n >> 29) rt_trap(3); } hp = p + n; align(); return MK(p, n); }
u64 rt_read(u64 s, i64 line) { u8 *q = (u8 *)hp; memcpy(q, SP(s), SN(s)); q[SN(s)] = 0; long f = sys(OPENAT, -100, (long)q, 0, 0, 0, 0); if (f < 0) rt_trap(line << 4 | 5); u64 r = slurp(f); sys(CLOSE, f, 0, 0, 0, 0, 0); return r; }
void rt_write(u64 s, u64 t, i64 line) { u8 *q = (u8 *)hp; memcpy(q, SP(s), SN(s)); q[SN(s)] = 0; long f = sys(OPENAT, -100, (long)q, 577, 0644, 0, 0); if (f < 0) rt_trap(line << 4 | 5); u8 *p = SP(t); i64 n = SN(t); while (n > 0) { long k = sys(WRITE, f, (long)p, n, 0, 0, 0); if (k <= 0) break; p += k; n -= k; } sys(CLOSE, f, 0, 0, 0, 0, 0); }
/* stdin window: tokens inside a region point into it, tokens that must live longer are copied */
COLD static int more(void) { if (eof) return 0; if (!ip) ip = ie = IS; uz k = ie - ip; if (k == IB) return 0; memmove(IS, ip, k); ip = IS; ie = IS + k; if (we == ob + OB && !k) { u8 st[256]; st[24] = 0; if (!sys(FSTAT, 0, (long)st, 0, 0, 0, 0) && (*(u32 *)(st + 24) & 0170000) == 0020000) rt_flush(); }
  long r = sys(READ, 0, (long)ie, IB - k, 0, 0, 0); if (r <= 0) { eof = 1; return 0; } ie += r; return 1; }
u64 rt_input(void) { if (!ip) return slurp(0); u64 p = hp, k = ie - ip; memcpy((u8 *)p, ip, k); hp += k; ip = ie; u64 r = slurp(0); return MK(p, k + SN(r)); }
/* next line or word; *s receives the string */
HOT _Bool token1(int line, _Bool keep, u64 *s) { if (!ip) more();
#ifdef SIMD64
  if (LIKELY(ie - ip >= 64)) { v64 x = *(const v64 *)ip; u64 m = line ? MASK64(x == 10) : MASK64(x <= 32); u32 a = line ? 0 : __builtin_ctzll(~m | 1ULL << 63); m >>= a;
    if (LIKELY(m != 0)) { u32 k = __builtin_ctzll(m); u8 *p = ip + a; ip = p + k + line; if (LIKELY(k != 0)) { if (line && p[k - 1] == 13) k--; if (keep) { u64 q = newstr(k); copy((u8 *)q, p, k); p = (u8 *)q; } *s = MK(p, k); return 1; } if (line) { *s = 0; return 1; } } }
#endif
  if (!line) for (;;) { while (ip < ie && ws(*ip)) ip++; if (ip < ie) break; if (!more()) return 0; }
  uz k = 0; for (;;) { u8 *p = ip; uz m = ie - ip; if (line) k += scan(p + k, m - k, 10); else while (k < m && !ws(p[k])) k++; if (k < m) break;
    if (!more()) { if (!k) return 0; if (k == IB) { align(); u64 q = hp; for (;;) { u8 *z = ip; uz a = 0, b = ie - ip; while (a < b && !(line ? z[a] == 10 : ws(z[a]))) a++; memcpy((u8 *)hp, z, a); hp += a; ip += a; if (a < b) break; if (!more()) break; } if (line && ip < ie) ip++; k = hp - q; align(); *s = MK(q, k); return 1; } break; } }
  u8 *p = ip; ip += k; if (line && ip < ie) ip++; if (line && k && p[k - 1] == 13) k--; if (keep) { u64 q = newstr(k); copy((u8 *)q, p, k); p = (u8 *)q; } *s = MK(p, k); return 1; }
NI static _Bool slowword(_Bool keep, u64 *s) { return token1(0, keep, s); }
#if defined(WORDS) && defined(SIMD64)
static u64 wt, wc; static u8 *wb = IS - 64, *ws0;                     /* edges left in this block, last byte belonged to a word, block, start of an unfinished word */
HOT _Bool wout(u8 *p, u8 *e, _Bool keep, u64 *s) { u64 k = e - p; if (keep) { u64 q = newstr(k); copy((u8 *)q, p, k); p = (u8 *)q; } *s = MK(p, k); return 1; }
NI static _Bool wordblock(_Bool keep, u64 *s) { if (!ip) ip = ie = IS; for (;;) { if (!ws0 && wt) { ws0 = wb + __builtin_ctzll(wt); wt &= wt - 1; } if (wt) { u8 *e = wb + __builtin_ctzll(wt), *p = ws0; wt &= wt - 1; ws0 = 0; return wout(p, e, keep, s); }
    wb += 64; if (wb >= ie) { u64 k = ws0 ? ie - ws0 : 0; if (k > IB - 4096) { ip = ws0; ws0 = 0; slowword(keep, s); wb = ip - 64; wc = 0; return 1; } if (k) { memmove(IS, ws0, k); ws0 = IS; } long r = eof ? 0 : sys(READ, 0, (long)(IS + k), IB - k, 0, 0, 0);
      if (r <= 0) { eof = 1; ie = IS + k; wb = ie; if (!k) return 0; ws0 = 0; wc = 0; return wout(IS, ie, keep, s); } wb = IS + k; ie = wb + r; }
    v64 x = *(const v64 *)wb; u64 w = MASK64(x > 32); i64 left = ie - wb; wt = w ^ (w << 1 | wc); wc = w >> 63; if (left < 64) { u64 v = (1ULL << left) - 1; wt &= v; wc = w >> (left - 1) & 1; } } }
INL _Bool rt_word(_Bool keep, u64 *s) { u64 t = wt, r = t & (t - 1); if (LIKELY(r != 0 && !ws0)) { wt = r & (r - 1); return wout(wb + __builtin_ctzll(t), wb + __builtin_ctzll(r), keep, s); } return wordblock(keep, s); }
#else
_Bool rt_word(_Bool keep, u64 *s) { return slowword(keep, s); }
#endif
NI _Bool rt_linetok(_Bool keep, u64 *s) { return token1(1, keep, s); }
INL _Bool rt_token(int line, _Bool keep, u64 *s) { return line ? rt_linetok(keep, s) : rt_word(keep, s); }
u64 rt_line(i64 line) { u64 s = 0; if (!rt_token(1, 1, &s)) { if (line) rt_trap(line << 4 | 6); return 0; } align(); return s; }
u32 rt_tokens(int line) { u32 h = rt_list(0, 8); L *l = LH(h); u64 s; while (rt_token(line, 1, &s)) { align(); PUT(s) } return h; }
/* next integer; anything that is neither digit nor separator is an error */
#if defined(BLOCK) && defined(__SSE4_1__) && defined(SIMD64)
#include <immintrin.h>
static u64 em, carry, dash; static const u8 *bp = IS - 64, *be = IS; static i64 iline;
COLD static int chunk(void) { memcpy(IS - 64, be - 64, 64); i64 n = 0; while (n < IB) { long r = sys(READ, 0, (long)(IS + n), IB - n, 0, 0, 0); if (r <= 0) break; n += r; } bp = IS - 64; be = IS + n; for (int i = 0; i < 64; i++) IS[n + i] = ' '; return n > 0; }
/* find where numbers end in the next block; carry: the block before ended inside a number, dash: with a sign */
static int block(void) { for (;;) { bp += 64; if (bp >= be) { if (!chunk()) { if (dash) rt_trap(iline << 4 | 1); if (!carry) return 0; carry = 0; em = 1; bp = IS; return 1; } bp += 64; }
    v64 x = *(const v64 *)bp; u64 d = MASK64((v64)(x - '0') <= 9), g = MASK64((x == '-') | (x == '+')), s = MASK64((x <= 32) | (x == ',')), pd = d << 1 | carry;
    if (__builtin_expect((~(d | g | s) | (g & pd) | (g & ~(d >> 1) & ~(1ULL << 63)) | (dash & ~d & 1)) != 0, 0)) rt_trap(iline << 4 | 1); em = ~d & pd; carry = d >> 63; dash = g >> 63; if (be - bp < 64) carry = 0; if (em) return 1; } }
/* no branch depends on the number of digits: 16 digits are converted at once */
INL _Bool rt_nextint(i64 *out, i64 line) { if (__builtin_expect(!em, 0)) { iline = line; if (!block()) return 0; } const u8 *p = bp + __builtin_ctzll(em); em &= em - 1;
  static const u8 keep[32] = {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255};
  __m128i x = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)(p - 16)), _mm_set1_epi8('0')); u32 nd = 0xffff ^ _mm_movemask_epi8(_mm_cmpeq_epi8(_mm_min_epu8(x, _mm_set1_epi8(9)), x));
  if (__builtin_expect(!nd, 0)) { u64 v = 0, m = 1; int k = 0; while (k < 19 && (u8)(p[-1 - k] - '0') <= 9) v += m * (p[-1 - k] - '0'), m *= 10, k++; if ((u8)(p[-1 - k] - '0') <= 9 || v >> 63) rt_trap(line << 4 | 1); *out = p[-1 - k] == '-' ? -v : v; return 1; }
  u32 k = 32 - __builtin_clz(nd); i64 neg = -(i64)(p[(int)k - 17] == '-'); x = _mm_and_si128(x, _mm_loadu_si128((const __m128i *)(keep + 16 - k)));
  x = _mm_maddubs_epi16(x, _mm_set1_epi16(0x010a)); x = _mm_madd_epi16(x, _mm_set1_epi32(0x00010064)); x = _mm_packus_epi32(x, x); x = _mm_madd_epi16(x, _mm_set1_epi32(0x00012710)); u64 w = _mm_cvtsi128_si64(x); i64 v = (i64)(u32)w * 100000000 + (i64)(w >> 32); *out = (v ^ neg) - neg; return 1; }
#else
_Bool rt_nextint(i64 *o, i64 line) { for (;;) { if (ie - ip < 24) { while (ie - ip < 24 && more()) {} } while (ip < ie && (ws(*ip) || *ip == ',')) ip++; if (ip < ie && ie - ip >= 24) break; if (ip >= ie) { if (!more()) return 0; continue; } if (eof) break; }
  int neg = *ip == '-'; if (neg || *ip == '+') ip++; u64 v = 0; u8 *q = ip; while (ip < ie && (u8)(*ip - '0') < 10) v = v * 10 + *ip++ - '0'; if (ip == q || ip - q > 18 || ip < ie && !ws(*ip) && *ip != ',') rt_trap(line << 4 | 1); *o = neg ? -v : v; return 1; }
#endif
u32 rt_ints(i64 line) { u32 h = rt_list(0, 8); L *l = LH(h); i64 v; while (rt_nextint(&v, line)) PUT(v) return h; }
double rt_time(void) { i64 t[2]; sys(CLOCK, 1, (long)t, 0, 0, 0, 0); return t[0] + t[1] * 1e-9; }

/* ---- mathematics */
#if !defined(__SSE4_1__)
double floor(double x) { double t = (double)(i64)x; return x - x != 0 || x > 4e18 || x < -4e18 ? x : t - (t > x); }
double ceil(double x) { return -floor(-x); }
double trunc(double x) { return x - x != 0 || x > 4e18 || x < -4e18 ? x : (double)(i64)x; }
#endif
HOT double scalb2(double x, i64 n) { while (n > 1000) x *= 0x1p1000, n -= 1000; while (n < -1000) x *= 0x1p-1000, n += 1000; u64 u = (u64)(n + 1023) << 52; double t; __builtin_memcpy(&t, &u, 8); return x * t; }
double rt_exp(double x) { if (x != x) return x; if (x > 710) return __builtin_inf(); if (x < -746) return 0; double k = __builtin_floor(x * 1.4426950408889634 + .5), hi = x - k * 6.93147180369123816490e-01, lo = k * 1.90821492927058770002e-10, r = hi - lo, t = r * r;
  double c = r - t * (1.66666666666666019037e-01 + t * (-2.77777777770155933842e-03 + t * (6.61375632143793436117e-05 + t * (-1.65339022054652515390e-06 + t * 4.13813679705723846039e-08)))); return scalb2(1 - ((lo - (r * c) / (2 - c)) - hi), (i64)k); }
double rt_log(double x) { if (x < 0 || x != x) return __builtin_nan(""); if (x == 0) return -__builtin_inf(); if (x - x != 0) return x; int k = 0; if (x < 0x1p-1022) x *= 0x1p54, k = -54; u64 u = dbits(x); k += (int)(u >> 52) - 1023; u = (u & 0xfffffffffffffULL) | 0x3ff0000000000000ULL; __builtin_memcpy(&x, &u, 8); if (x > 1.4142135623730951) x *= .5, k++;
  double f = x - 1, s = f / (2 + f), z = s * s, wq = z * z, t1 = wq * (3.999999999940941908e-01 + wq * (2.222219843214978396e-01 + wq * 1.531383769920937332e-01)), t2 = z * (6.666666666666735130e-01 + wq * (2.857142874366239149e-01 + wq * (1.818357216161805012e-01 + wq * 1.479819860511658591e-01))), R = t1 + t2, h = .5 * f * f, dk = k;
  return dk * 6.93147180369123816490e-01 - ((h - (s * (h + R) + dk * 1.90821492927058770002e-10)) - f); }
static double ksin(double x) { double z = x * x; return x + x * z * (-1.66666666666666324348e-01 + z * (8.33333333332248946124e-03 + z * (-1.98412698298579493134e-04 + z * (2.75573137070700676789e-06 + z * (-2.50507602534068634195e-08 + z * 1.58969099521155010221e-10))))); }
static double kcos(double x) { double z = x * x, r = z * (4.16666666666666019037e-02 + z * (-1.38888888888741095749e-03 + z * (2.48015872894767294178e-05 + z * (-2.75573143513906633035e-07 + z * (2.08757232129817482790e-09 + z * -1.13596475577881948265e-11))))), h = .5 * z, q = 1 - h; return q + (((1 - q) - h) + z * r); }
static i64 red(double x, double *r) { double n = __builtin_floor(x * 6.36619772367581382433e-01 + .5); double a = x - n * 1.57079632673412561417e+00, b = n * 6.07710050650619224932e-11, c = a - b, t = a, e = n * 6.07710050630396597660e-11; b = n * 6.07710050630396597660e-11; (void)t; (void)e; c = a - b; b = n * 2.02226624879595063154e-21 - ((a - c) - b); *r = c - b; return (i64)n; }
double rt_sin(double x) { if (x - x != 0) return __builtin_nan(""); double r; i64 q = red(x, &r); double v = q & 1 ? kcos(r) : ksin(r); return q & 2 ? -v : v; }
double rt_cos(double x) { if (x - x != 0) return __builtin_nan(""); double r; i64 q = red(x, &r) + 1; double v = q & 1 ? kcos(r) : ksin(r); return q & 2 ? -v : v; }
double rt_tan(double x) { return rt_sin(x) / rt_cos(x); }
double rt_atan(double x) { double a = x < 0 ? -x : x, b = 0; int inv = 0; if (a > 1) { a = 1 / a; inv = 1; } if (a > 0.41421356237309503) { a = (a - 1) / (a + 1); b = 7.85398163397448278999e-01; } double z = a * a, y = z * z;
  double s1 = z * (3.33333333333329318027e-01 + y * (1.42857142725034663711e-01 + y * (9.09088713343650656196e-02 + y * (6.66107313738753120669e-02 + y * (4.97687799461593236017e-02 + y * 1.62858201153657823623e-02))))), s2 = y * (-1.99999999998764832476e-01 + y * (-1.11111104054623557880e-01 + y * (-7.69187620504482999495e-02 + y * (-5.83357013379057348645e-02 + y * -3.65315727442169155270e-02))));
  double r = b + (a - a * (s1 + s2)); if (inv) r = 1.57079632679489655800e+00 - r; return x < 0 ? -r : r; }
double rt_atan2(double y, double x) { if (x > 0) return rt_atan(y / x); if (x < 0) return rt_atan(y / x) + (y < 0 ? -3.14159265358979311600e+00 : 3.14159265358979311600e+00); return y > 0 ? 1.57079632679489655800e+00 : y < 0 ? -1.57079632679489655800e+00 : 0; }
double rt_powi(double x, i64 n) { double r = 1; u64 k = n < 0 ? -(u64)n : n; while (k) { if (k & 1) r *= x; x *= x; k >>= 1; } return n < 0 ? 1 / r : r; }
double rt_pow(double x, double y) { if (y == (double)(i64)y && y < 1024 && y > -1024) return rt_powi(x, (i64)y); return rt_exp(y * rt_log(x)); }
i64 rt_ipow(i64 x, i64 n, i64 line) { if (n < 0) rt_trap(line << 4 | 3); i64 r = 1; while (n) { if (n & 1) r = (u64)r * x; x = (u64)x * x; n >>= 1; } return r; }

void mote_main(void);
__attribute__((noreturn)) void rt_main(long *sp) { argp = sp;
#ifdef HEAP
  heap();
#endif
  mote_main(); rt_exit(0); }
