/* tiny libc-free launcher: ru_maxrss of a child includes the launcher itself, so a Python parent would falsify it.
   usage: meas input exe   -> fd 2: wall_ns cpu_us rss_kib status */
static long sys(long n, long a, long b, long c, long d) { register long r10 __asm__("r10") = d; long r;
  __asm__ volatile("syscall" : "=a"(r) : "a"(n), "D"(a), "S"(b), "d"(c), "r"(r10) : "rcx", "r11", "memory"); return r; }
__asm__(".globl _start\n_start: mov %rsp,%rdi\n and $-64,%rsp\n call go\n");
static char b[128]; static int n; static void num(long v) { char t[24]; int i = 0; do t[i++] = '0' + v % 10; while (v /= 10); while (i) b[n++] = t[--i]; b[n++] = ' '; }
void go(long *sp) { char **av = (char **)(sp + 1); long t0[2], t1[2], ru[18]; int st;
  sys(228, 1, (long)t0, 0, 0); long p = sys(57, 0, 0, 0, 0);
  if (!p) { long f = sys(2, (long)av[1], 0, 0, 0); sys(33, f, 0, 0, 0); char *a[] = {av[2], 0}; char *e[] = {0}; sys(59, (long)av[2], (long)a, (long)e, 0); sys(231, 127, 0, 0, 0); }
  sys(61, p, (long)&st, 0, (long)ru); sys(228, 1, (long)t1, 0, 0);
  num((t1[0] - t0[0]) * 1000000000 + t1[1] - t0[1]); num((ru[0] + ru[2]) * 1000000 + ru[1] + ru[3]); num(ru[4]); num(st); sys(1, 2, (long)b, n, 0); sys(231, 0, 0, 0, 0); }
