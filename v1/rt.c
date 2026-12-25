/* Mote runtime: freestanding, no libc, no allocator, only what a program uses is linked. */
typedef unsigned char u8; typedef unsigned int u32; typedef unsigned long long u64; typedef long long i64; typedef __SIZE_TYPE__ uz;
#define SMALL __attribute__((minsize, noinline))
#define HOT static inline __attribute__((always_inline))

#if defined(__x86_64__)
static long sys(long n, long a, long b, long c, long d, long e, long f) {
  register long r10 __asm__("r10") = d, r8 __asm__("r8") = e, r9 __asm__("r9") = f; long r;
  __asm__ volatile("syscall" : "=a"(r) : "a"(n), "D"(a), "S"(b), "d"(c), "r"(r10), "r"(r8), "r"(r9) : "rcx", "r11", "memory"); return r; }
enum { READ = 0, WRITE = 1, MMAP = 9, MADVISE = 28, FSTAT = 5, EXIT = 60 };
__asm__(".globl _start\n_start: mov %rsp,%rdi\n and $-64,%rsp\n call rt_main\n");
#elif defined(__aarch64__)
static long sys(long n, long a, long b, long c, long d, long e, long f) {
  register long x8 __asm__("x8") = n, x0 __asm__("x0") = a, x1 __asm__("x1") = b, x2 __asm__("x2") = c, x3 __asm__("x3") = d, x4 __asm__("x4") = e, x5 __asm__("x5") = f;
  __asm__ volatile("svc 0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5) : "memory"); return x0; }
enum { READ = 63, WRITE = 64, MMAP = 222, MADVISE = 233, FSTAT = 80, EXIT = 93 };
__asm__(".globl _start\n_start: mov x0,sp\n bl rt_main\n");
#elif defined(__riscv)
static long sys(long n, long a, long b, long c, long d, long e, long f) {
  register long a7 __asm__("a7") = n, a0 __asm__("a0") = a, a1 __asm__("a1") = b, a2 __asm__("a2") = c, a3 __asm__("a3") = d, a4 __asm__("a4") = e, a5 __asm__("a5") = f;
  __asm__ volatile("ecall" : "+r"(a0) : "r"(a7), "r"(a1), "r"(a2), "r"(a3), "r"(a4), "r"(a5) : "memory"); return a0; }
enum { READ = 63, WRITE = 64, MMAP = 222, MADVISE = 233, FSTAT = 80, EXIT = 93 };
__asm__(".globl _start\n_start: mv a0,sp\n call rt_main\n");
#endif

void *memcpy(void *d, const void *s, uz n) { u8 *a = d; const u8 *b = s;
#if defined(__x86_64__)
  __asm__ volatile("rep movsb" : "+D"(a), "+S"(b), "+c"(n) :: "memory");
#else
  while (n--) *a++ = *b++;
#endif
  return d; }
void *memset(void *d, int c, uz n) { u8 *a = d;
#if defined(__x86_64__)
  __asm__ volatile("rep stosb" : "+D"(a), "+c"(n) : "a"(c) : "memory");
#else
  while (n--) *a++ = c;
#endif
  return d; }
void *memmove(void *d, const void *s, uz n) { u8 *a = d; const u8 *b = s; if (a <= b) while (n--) *a++ = *b++; else while (n--) a[n] = b[n]; return d; }

#if defined(__x86_64__) && !defined(__SSE4_1__)
__attribute__((used)) double floor(double x) { double t = (double)(i64)x; return t - (t > x); }
__attribute__((used)) double ceil(double x) { double t = (double)(i64)x; return t + (t < x); }
#endif

/* ---- output: one static buffer, flushed when full and at exit */
static u8 ob[4096]; static u32 on; static long *argp;
SMALL static void flush(void) { u8 *p = ob; while (on) { long k = sys(WRITE, 1, (long)p, on, 0, 0, 0); if (k <= 0) break; p += k; on -= k; } on = 0; }
SMALL void rt_char(int c) { ob[on++] = c; if (on == sizeof ob) flush(); }
SMALL void rt_str(const u8 *s, i64 n) { while (n-- > 0) rt_char(*s++); }
SMALL void rt_num(i64 v) { u8 b[24]; int i = 0; u64 u = v; if (v < 0) { rt_char('-'); u = -u; } do b[i++] = '0' + u % 10; while (u /= 10); while (i) rt_char(b[--i]); }
SMALL void rt_flt(double x) {                      /* fixed, 9 decimals */
  if (x != x) { rt_str((u8 *)"NaN", 3); return; }
  if (x < 0) { rt_char('-'); x = -x; }
  if (x > 9e18) { if (x > 1.7e308) { rt_str((u8 *)"inf", 3); return; } int e = 0; while (x >= 10) x /= 10, e++; rt_flt(x); rt_char('e'); rt_num(e); return; }
  u64 i = (u64)x; u64 f = (u64)((x - (double)i) * 1e9 + 0.5); if (f >= 1000000000) f -= 1000000000, i++;
  rt_num(i); rt_char('.'); for (u32 d = 100000000; d; d /= 10) rt_char('0' + f / d % 10); }
SMALL __attribute__((noreturn)) static void quit(int c) { flush(); for (;;) sys(EXIT, c, 0, 0, 0, 0, 0); }
void rt_oob(void) { rt_str((u8 *)"index out of bounds\n", 20); quit(1); }
void mote_main(void);
__attribute__((noreturn)) void rt_main(long *sp) {
#ifdef USE_ARG
  argp = sp;
#endif
  mote_main(); quit(0); }
i64 rt_arg(void) { i64 v = 0; if (*argp < 2) return 0; u8 *s = (u8 *)argp[2]; int n = *s == '-'; s += n; while (*s) v = v * 10 + *s++ - '0'; return n ? -v : v; }

/* ---- memory: one reserved address range, bumped; pages cost nothing until touched */
static u8 *hp;
SMALL static void heap(void) { if (!hp) { hp = (u8 *)sys(MMAP, 0, 1L << 40, 3, 0x4022, -1, 0) + 4096; } }
SMALL void *rt_alloc(i64 n) { heap(); if (n >= 4 << 20) { hp = (u8 *)(((u64)hp + (2 << 20) - 1) & -(2L << 20)); sys(MADVISE, (long)hp, (n + (2 << 20) - 1) & -(2L << 20), 14, 0, 0, 0); }
  u8 *p = hp; hp += (n + 512 + 63) & ~63LL; return p; }
/* arrays filled from a large input file: ask for huge pages, small inputs stay small */
SMALL static i64 insize(void) { i64 st[32]; st[6] = 0; return sys(FSTAT, 0, (long)st, 0, 0, 0, 0) ? 0 : st[6]; }
void *rt_open(void) { heap(); return hp; }
void rt_close(i64 n) { hp += (n + 512 + 63) & ~63LL; }
SMALL void rt_huge(void *p, i64 n) { u64 a = ((u64)p + 4095) & ~4095ULL; sys(MADVISE, a, n & ~4095LL, 14, 0, 0, 0); }

/* ---- input: 64 KiB window over stdin */
#define IB 65536
static u8 ibuf[IB + 128]; static u8 *ip, *ie; static int eof;
#define IS (ibuf + 64)
/* keep the unread tail, read more; returns 0 at end of input */
SMALL static int more(void) { if (eof) return 0; if (!ip) ip = ie = IS; uz k = ie - ip; if (k == IB) { return 0; } memmove(IS, ip, k); ip = IS; ie = IS + k;
  long r = sys(READ, 0, (long)ie, IB - k, 0, 0, 0); if (r <= 0) { eof = 1; for (int i = 0; i < 32; i++) ie[i] = 0; return 0; } ie += r; return 1; }
i64 rt_chunk(u8 **p) { ip = ie = IS; if (!more()) return 0; *p = ip; return ie - ip; }
HOT u64 ld8(const u8 *p) { u64 w; __builtin_memcpy(&w, p, 8); return w; }
#define H8 0x8080808080808080ULL
HOT u64 nondigit(u64 w) { w ^= 0x3030303030303030ULL; return (((w & ~H8) + 0x7676767676767676ULL) | w) & H8; }
#if defined(BLOCK) && defined(__SSE4_1__)
#include <immintrin.h>
typedef u8 v64 __attribute__((vector_size(64), aligned(1))); typedef _Bool b64 __attribute__((ext_vector_type(64)));
HOT u64 bits(b64 b) { u64 m; __builtin_memcpy(&m, &b, 8); return m; }
static u64 em, carry; static const u8 *bp = IS - 64, *be = IS;
/* load the next 64 KiB; the 64 bytes in front keep the end of the previous chunk */
SMALL static int chunk(void) { memcpy(IS - 64, be - 64, 64); i64 n = 0; while (n < IB) { long r = sys(READ, 0, (long)(IS + n), IB - n, 0, 0, 0); if (r <= 0) break; n += r; }
  bp = IS - 64; be = IS + n; for (int i = 0; i < 64; i++) IS[n + i] = 0; return n > 0; }
/* branch-free per number: a bit mask marks where numbers end, 16 digits are converted at once */
HOT int nextint(i64 *out) {
  while (__builtin_expect(!em, 0)) {
    bp += 64;
    if (__builtin_expect(bp >= be, 0)) { if (!chunk()) { if (!carry) return 0; carry = 0; em = 1; bp = IS; break; } bp += 64; }
    u64 d = bits(__builtin_convertvector((v64)(*(const v64 *)bp - '0') <= 9, b64)); i64 left = be - bp;
    em = ~d & (d << 1 | carry); carry = d >> 63;
    if (__builtin_expect(left < 64, 0)) { em &= (1ULL << left) - 1; carry = d >> (left - 1) & 1; }
  }
  const u8 *p = bp + __builtin_ctzll(em); em &= em - 1;
  static const u8 keep[32] = {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255};
  __m128i x = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)(p - 16)), _mm_set1_epi8('0'));
  u32 nd = 0xffff ^ _mm_movemask_epi8(_mm_cmpeq_epi8(_mm_min_epu8(x, _mm_set1_epi8(9)), x));
  if (__builtin_expect(!nd, 0)) { u64 v = 0, m = 1; int k = 0; while (k < 20 && (u8)(p[-1 - k] - '0') <= 9) v += m * (p[-1 - k] - '0'), m *= 10, k++; *out = p[-1 - k] == '-' ? -v : v; return 1; }
  u32 k = 32 - __builtin_clz(nd);                                  /* first digit inside the 16 byte window */
  i64 neg = -(i64)(p[(int)k - 17] == '-');
  x = _mm_and_si128(x, _mm_loadu_si128((const __m128i *)(keep + 16 - k)));
  x = _mm_maddubs_epi16(x, _mm_set1_epi16(0x010a)); x = _mm_madd_epi16(x, _mm_set1_epi32(0x00010064));
  x = _mm_packus_epi32(x, x); x = _mm_madd_epi16(x, _mm_set1_epi32(0x00012710)); u64 w = _mm_cvtsi128_si64(x);
  i64 v = (i64)(u32)w * 100000000 + (i64)(w >> 32); *out = (v ^ neg) - neg; return 1;
}
#else
/* next integer, 8 digits per step without a digit loop */
HOT int nextint(i64 *out) {
  for (;;) {
    if (__builtin_expect(ie - ip < 40, 0)) { while (ie - ip < 40 && more()) {} if (ip >= ie) return 0; }
    u64 d = ~nondigit(ld8(ip)) & H8;
    if (__builtin_expect(!d, 0)) { ip += 8; continue; }
    ip += __builtin_ctzll(d) >> 3; if (__builtin_expect(ip >= ie, 0)) return 0;
    i64 neg = -(i64)(ip[-1] == '-'), v = 0;
    for (;;) {
      u64 w = ld8(ip), q = nondigit(w); w ^= 0x3030303030303030ULL; int n = 8;
      if (__builtin_expect(q != 0, 1)) { n = __builtin_ctzll(q) >> 3; if (!n) break; w <<= 64 - 8 * n; }
      w = w * 10 + (w >> 8); w = ((w & 0x000000FF000000FFULL) * 0x000F424000000064ULL + ((w >> 16) & 0x000000FF000000FFULL) * 0x0000271000000001ULL) >> 32;
      static const u32 p10[9] = {1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000};
      v = v * p10[n] + (i64)(u32)w; ip += n; if (n < 8) break;
    }
    *out = (v ^ neg) - neg; return 1;
  }
}
#endif
__attribute__((always_inline)) _Bool rt_int(i64 *o) { return nextint(o); }
i64 rt_int1(void) { i64 v = 0; nextint(&v); return v; }
i64 rt_ints(i64 **out) { i64 *a = rt_open(), n = 0; i64 z = insize(); if (z > 8 << 20) { a = (i64 *)(((u64)hp + (2 << 20) - 1) & -(2L << 20)); hp = (u8 *)a; sys(MADVISE, (long)a, (z / 2 * 8 + (2 << 20)) & -(2L << 20), 14, 0, 0, 0); } *out = a; while (nextint(a + n)) n++; rt_close(n * 8); return n; }
i64 rt_bytes(u8 **out) { u8 *a = rt_open(); i64 n = 0; *out = a; for (;;) { long r = sys(READ, 0, (long)(a + n), 1 << 24, 0, 0, 0); if (r <= 0) break; n += r; } rt_close(n); return n; }
HOT int sp(u8 c) { return c <= 32; }
HOT int token(int line, u8 **s, i64 *n) {
  if (!ip) more();
  if (!line) { for (;;) { while (ip < ie && sp(*ip)) ip++; if (ip < ie || !more()) break; } if (ip >= ie) return 0; }
  uz k = 0;
  for (;;) { u8 *p = ip; uz m = ie - ip; if (line) while (k < m && p[k] != 10) k++; else while (k < m && !sp(p[k])) k++;
    if (k < m) break; if (!more()) { if (!k) return 0; break; } }
  *s = ip; *n = k; ip += k; if (line && ip < ie) ip++; if (line && k && (*s)[k - 1] == 13) --*n; return 1; }
_Bool rt_token(int line, u8 **s, i64 *n) { return token(line, s, n); }
/* token that must outlive the window: grows directly in the arena */
SMALL void rt_keep(int line, u8 **s, i64 *n) { u8 *a = rt_open(); i64 k = 0; *s = a; if (!line) for (;;) { while (ip < ie && sp(*ip)) ip++; if (ip < ie || !more()) break; }
  for (;;) { if (ip >= ie && !more()) break; u8 c = *ip++; if (line ? c == 10 : sp(c)) break; a[k++] = c; } if (line && k && a[k - 1] == 13) k--; *n = k; rt_close(k); }

/* ---- sort: range-adaptive LSD radix sort; keys below 2^32 of span are sorted inside the array's own memory */
#define PASSES(T, KEY) \
  for (int s = 0; s < bits; s += 11) { u32 *h = H[s / 11]; T *t; u32 c = 0; if (h[KEY(a[0]) >> s & 2047] == n) continue; \
    for (int i = 0; i < 2048; i++) { u32 x = h[i]; h[i] = c; c += x; } \
    for (i64 i = 0; i < n; i++) { T k = a[i]; b[h[KEY(k) >> s & 2047]++] = k; } t = a; a = b; b = t; }
#define ID(x) (x)
static u32 H[6][2048];
static void radix(u64 *v, i64 n, u64 flip) {
  u64 lo = ~0ULL, hi = 0; for (i64 i = 0; i < n; i++) { u64 k = v[i] ^ flip; lo = k < lo ? k : lo; hi = k > hi ? k : hi; }
  int bits = hi == lo ? 0 : 64 - __builtin_clzll(hi - lo); if (!bits) return; memset(H, 0, sizeof H);
  if (bits <= 32) { u32 *a = (u32 *)v, *b = a + n, *a0 = a;
    for (i64 i = 0; i < n; i++) { u32 k = (u32)((v[i] ^ flip) - lo); a[i] = k; H[0][k & 2047]++; H[1][k >> 11 & 2047]++; H[2][k >> 22]++; }
    PASSES(u32, ID)
    if (a == a0) for (i64 i = n; i--;) v[i] = (a[i] + lo) ^ flip; else for (i64 i = 0; i < n; i++) v[i] = (a[i] + lo) ^ flip;
  } else { u64 *a = v, *b = rt_alloc(n * 8);
    for (i64 i = 0; i < n; i++) { u64 k = (v[i] ^ flip) - lo; a[i] = k; for (int s = 0; s < 6; s++) H[s][k >> (11 * s) & 2047]++; }
    PASSES(u64, ID)
    for (i64 i = 0; i < n; i++) v[i] = (a[i] + lo) ^ flip; } }
static void insertion(i64 *a, i64 n) { for (i64 i = 1; i < n; i++) { i64 k = a[i], j = i; while (j && a[j - 1] > k) a[j] = a[j - 1], j--; a[j] = k; } }
void rt_sort(i64 *a, i64 n) { if (n < 48) { insertion(a, n); return; } radix((u64 *)a, n, 1ULL << 63); }
void rt_sortf(double *d, i64 n) { i64 *a = (i64 *)d; for (i64 i = 0; i < n; i++) a[i] ^= (i64)((u64)(a[i] >> 63) >> 1); rt_sort(a, n); for (i64 i = 0; i < n; i++) a[i] ^= (i64)((u64)(a[i] >> 63) >> 1); }

/* k-th smallest without sorting: one histogram narrows the range, only its bucket survives */
i64 rt_select(const i64 *a, i64 n, i64 k) {
  for (;;) {
    if (n < 64) { i64 b[64]; for (i64 i = 0; i < n; i++) b[i] = a[i]; insertion(b, n); return b[k]; }
    i64 lo = a[0], hi = a[0]; for (i64 i = 0; i < n; i++) { lo = a[i] < lo ? a[i] : lo; hi = a[i] > hi ? a[i] : hi; }
    if (lo == hi) return lo;
    int sh = 64 - __builtin_clzll((u64)hi - lo) - 11; if (sh < 0) sh = 0; u32 *h = H[0]; memset(h, 0, sizeof H[0]);
    for (i64 i = 0; i < n; i++) h[((u64)a[i] - lo) >> sh]++;
    u64 q = 0; while (k >= h[q]) k -= h[q++];
    i64 *b = rt_alloc(h[q] * 8 + 8), m = 0; for (i64 i = 0; i < n; i++) { b[m] = a[i]; m += ((u64)a[i] - lo) >> sh == q; }
    a = b; n = m; if (!sh) return a[0]; } }

/* ---- tally: streaming word count; memory grows with distinct words, not with input */
typedef struct { u64 a, b; u32 off, len; i64 cnt; } Ent;                 /* words up to 16 bytes are compared inside the entry */
static Ent *tb; static u64 tm, tn; static u8 *tx; static u64 txn;
HOT u64 mix(u64 a, u64 b) { unsigned __int128 r = (unsigned __int128)a * b; return (u64)r ^ (u64)(r >> 64); }
HOT u64 slot(u64 a, u64 b) { return mix(a ^ 0xA0761D6478BD642FULL, b ^ 0xE7037ED1A0B428DBULL); }
static const u64 low[17][2] = {{0,0},{0xff,0},{0xffff,0},{0xffffff,0},{0xffffffff,0},{0xffffffffff,0},{0xffffffffffff,0},{0xffffffffffffff,0},{~0ULL,0},{~0ULL,0xff},{~0ULL,0xffff},{~0ULL,0xffffff},{~0ULL,0xffffffff},{~0ULL,0xffffffffff},{~0ULL,0xffffffffffff},{~0ULL,0xffffffffffffff},{~0ULL,~0ULL}};
SMALL static void grow(void) { Ent *o = tb; u64 m = tm; tm = m ? m * 4 + 3 : 1023; tb = rt_alloc((tm + 1) * sizeof(Ent)); if (o) for (u64 i = 0; i <= m; i++) if (o[i].len) { u64 j = slot(o[i].a, o[i].b) & tm; while (tb[j].len) j = (j + 1) & tm; tb[j] = o[i]; } }
static int same(const u8 *a, const u8 *b, u64 n) { while (n--) if (*a++ != *b++) return 0; return 1; }
HOT void count(const u8 *s, u64 n) {
  u64 a, b;
  if (__builtin_expect(n <= 16, 1)) { a = ld8(s) & low[n][0]; b = ld8(s + 8) & low[n][1]; }
  else { a = n; b = ld8(s + n - 8); for (u64 i = 0; i + 8 <= n; i += 8) a = mix(a ^ ld8(s + i), 0x9E3779B97F4A7C15ULL); }
  for (u64 j = slot(a, b) & tm;; j = (j + 1) & tm) { Ent *e = tb + j;
    if (__builtin_expect(e->a == a && e->b == b && e->len == n, 1) && (n <= 16 || same(tx + e->off, s, n))) { e->cnt++; return; }
    if (!e->len) { *e = (Ent){a, b, txn, n, 1}; memcpy(tx + txn, s, n); txn += n; if (++tn * 2 > tm) grow(); return; } } }
static int before(const Ent *a, const Ent *b) { if (a->cnt != b->cnt) return a->cnt > b->cnt; const u8 *p = tx + a->off, *q = tx + b->off; u32 n = a->len < b->len ? a->len : b->len;
  for (u32 i = 0; i < n; i++) if (p[i] != q[i]) return p[i] < q[i]; return a->len < b->len; }
i64 rt_tally(int line) {
  heap(); tx = hp; hp += 1L << 36; grow();                               /* text area: reserved address space only */
#if defined(BLOCK) && defined(__SSE4_1__)
  if (!line) { const u8 *st = 0; u8 *p = IS, *e = IS; u64 c = 0;          /* st: start of the word being scanned */
    for (;;) { uz k = st ? e - st : 0; if (k >= IB - 4096) k = 0; if (k) { memmove(IS, st, k); st = IS; } p = IS + k;
      long r = sys(READ, 0, (long)p, IB - k, 0, 0, 0); if (r <= 0) { if (st) { for (int i = 0; i < 16; i++) p[i] = 0; count(st, p - st); } break; } e = p + r;
      for (; p < e; p += 64) { u64 w = bits(__builtin_convertvector(*(const v64 *)p > 32, b64)); if (__builtin_expect(e - p < 64, 0)) w &= (1ULL << (e - p)) - 1;
        u64 t = w ^ (w << 1 | c); c = w >> 63;                            /* bits where words start or end, alternating */
        if (__builtin_expect(e - p < 64, 0)) { t &= (1ULL << (e - p)) - 1; c = w >> (e - p - 1) & 1; }
        if (st && t) { count(st, p + __builtin_ctzll(t) - st); st = 0; t &= t - 1; }
        while (t) { const u8 *b = p + __builtin_ctzll(t); t &= t - 1; if (!t) { st = b; break; } count(b, p + __builtin_ctzll(t) - b); t &= t - 1; } } }
    return tn; }
#endif
  u8 *s; i64 n; while (token(line, &s, &n)) if (n) count(s, n);
  return tn; }
/* print the first k entries: heap selection, so a top-10 never sorts the table */
void rt_table(i64 k) { u64 m = 0; for (u64 i = 0; i <= tm; i++) if (tb[i].len) tb[m++] = tb[i];
#define DOWN(r) for (u64 i = r;;) { u64 c = 2 * i + 1; if (c >= m) break; if (c + 1 < m && before(tb + c + 1, tb + c)) c++; if (!before(tb + c, tb + i)) break; Ent t = tb[i]; tb[i] = tb[c]; tb[c] = t; i = c; }
  for (u64 r = m / 2; r--;) DOWN(r)
  while (k-- > 0 && m) { rt_str(tx + tb->off, tb->len); rt_char(' '); rt_num(tb->cnt); rt_char('\n'); tb[0] = tb[--m]; DOWN(0) } }
