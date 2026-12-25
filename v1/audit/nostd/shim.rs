// Minimal stand-in for std: direct syscalls, bump/mmap allocator, core::fmt output. Lets the unchanged benchmark sources run without std and libc.
#[allow(unused_imports)]
use alloc::{string::String, vec, vec::Vec};
use core::alloc::{GlobalAlloc, Layout};
use core::arch::{asm, global_asm};

global_asm!(".globl _start", "_start: and rsp, -64", "call {m}", m = sym entry);
unsafe fn sys(n: usize, a: usize, b: usize, c: usize, d: usize, e: usize, f: usize) -> isize {
    let r;
    unsafe { asm!("syscall", inlateout("rax") n as isize => r, in("rdi") a, in("rsi") b, in("rdx") c, in("r10") d, in("r8") e, in("r9") f, out("rcx") _, out("r11") _) };
    r
}
static mut OUT: [u8; 4096] = [0; 4096];
static mut LEN: usize = 0;
struct Out;
impl core::fmt::Write for Out {
    fn write_str(&mut self, s: &str) -> core::fmt::Result {
        for &b in s.as_bytes() {
            unsafe {
                if LEN == 4096 { flush() }
                (&raw mut OUT as *mut u8).add(LEN).write(b);
                LEN += 1;
            }
        }
        Ok(())
    }
}
unsafe fn flush() { unsafe { sys(1, 1, &raw const OUT as usize, LEN, 0, 0, 0); LEN = 0; } }
fn exit(c: usize) -> ! { unsafe { flush(); sys(231, c, 0, 0, 0, 0, 0); } loop {} }
extern "C" fn entry() -> ! { main(); exit(0) }
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! { exit(101) }
#[allow(unused_macros)]
macro_rules! println { ($($t:tt)*) => {{ use core::fmt::Write; let _ = writeln!(Out, $($t)*); }} }

// lean output without core::fmt, the counterpart of Mote's rt_num / rt_flt
#[allow(dead_code)]
fn text(s: &str) { use core::fmt::Write; let _ = Out.write_str(s); }
#[allow(dead_code)]
fn num(v: i64) {
    let (mut b, mut i, mut u) = ([0u8; 20], 20, v.unsigned_abs());
    if v < 0 { text("-") }
    loop { i -= 1; unsafe { *b.get_unchecked_mut(i) = b'0' + (u % 10) as u8 }; u /= 10; if u == 0 { break } }
    text(unsafe { core::str::from_utf8_unchecked(b.get_unchecked(i..)) });
}
#[allow(dead_code)]
fn flt(x: f64) {
    if x < 0.0 { text("-") }
    let x = if x < 0.0 { -x } else { x };
    let (mut i, mut f) = (x as u64, ((x - x as u64 as f64) * 1e9 + 0.5) as u64);
    if f >= 1_000_000_000 { f -= 1_000_000_000; i += 1 }
    num(i as i64); text(".");
    let mut d = 100_000_000;
    while d > 0 { num((f / d % 10) as i64); d /= 10 }
}
struct Heap;
static mut CUR: usize = 0;
static mut END: usize = 0;
const BIG: usize = 1 << 17;
static mut FREE: [usize; 18] = [0; 18]; // one free list per power of two
fn class(l: Layout) -> usize { l.size().max(l.align()).max(16).next_power_of_two().trailing_zeros() as usize }
unsafe fn map(n: usize) -> usize { unsafe { sys(9, 0, n, 3, 0x22, usize::MAX, 0) as usize } }
unsafe impl GlobalAlloc for Heap {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        unsafe {
            if l.size() >= BIG { return map(l.size()) as *mut u8 }
            let k = class(l);
            let f = FREE[k];
            if f != 0 { FREE[k] = *(f as *const usize); return f as *mut u8 }
            let mut p = (CUR + l.align() - 1) & !(l.align() - 1);
            if CUR == 0 || p + (1 << k) > END { p = map(1 << 20); END = p + (1 << 20); }
            CUR = p + (1 << k);
            p as *mut u8
        }
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) { unsafe { if l.size() >= BIG { sys(11, p as usize, l.size(), 0, 0, 0, 0); } else { let k = class(l); *(p as *mut usize) = FREE[k]; FREE[k] = p as usize; } } }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        unsafe {
            if l.size() >= BIG && n >= BIG { return sys(25, p as usize, l.size(), n, 1, 0, 0) as *mut u8 }
            let q = self.alloc(Layout::from_size_align_unchecked(n, l.align()));
            core::ptr::copy_nonoverlapping(p, q, l.size().min(n));
            self.dealloc(p, l);
            q
        }
    }
}
#[global_allocator]
static HEAP: Heap = Heap;

#[unsafe(no_mangle)]
unsafe extern "C" fn memcpy(d: *mut u8, s: *const u8, n: usize) -> *mut u8 { unsafe { asm!("rep movsb", inout("rdi") d => _, inout("rsi") s => _, inout("rcx") n => _) }; d }
#[unsafe(no_mangle)]
unsafe extern "C" fn memset(d: *mut u8, c: i32, n: usize) -> *mut u8 { unsafe { asm!("rep stosb", inout("rdi") d => _, in("al") c as u8, inout("rcx") n => _) }; d }
#[unsafe(no_mangle)]
unsafe extern "C" fn memmove(d: *mut u8, s: *const u8, n: usize) -> *mut u8 {
    unsafe { if (d as usize) <= s as usize { return memcpy(d, s, n) } let mut i = n; while i > 0 { i -= 1; asm!("mov {t}, [{s}]", "mov [{d}], {t}", t = out(reg_byte) _, s = in(reg) s.add(i), d = in(reg) d.add(i)); } }
    d
}
#[unsafe(no_mangle)]
unsafe extern "C" fn memcmp(a: *const u8, b: *const u8, n: usize) -> i32 {
    let mut i = 0;
    while i < n { let (x, y) = unsafe { (a.add(i).read_volatile(), b.add(i).read_volatile()) }; if x != y { return x as i32 - y as i32 } i += 1; }
    0
}
#[unsafe(no_mangle)]
unsafe extern "C" fn bcmp(a: *const u8, b: *const u8, n: usize) -> i32 { unsafe { memcmp(a, b, n) } }

#[allow(dead_code)]
trait Float { fn sqrt(self) -> f64; fn powi(self, n: i32) -> f64; }
impl Float for f64 {
    #[inline(always)]
    fn sqrt(self) -> f64 { use core::arch::x86_64::*; unsafe { let x = _mm_set_sd(self); _mm_cvtsd_f64(_mm_sqrt_sd(x, x)) } }
    #[inline(always)]
    fn powi(self, n: i32) -> f64 { let mut r = 1.0; for _ in 0..n { r *= self } r }
}
#[allow(dead_code)]
mod std {
    pub mod io {
        use alloc::{string::String, vec::Vec};
        pub struct Stdin;
        pub fn stdin() -> Stdin { Stdin }
        pub fn read_to_string(_: Stdin) -> Result<String, ()> {
            unsafe {
                let mut st = [0usize; 32];
                crate::sys(5, 0, st.as_mut_ptr() as usize, 0, 0, 0, 0);
                let mut v: Vec<u8> = Vec::with_capacity(st[6] + 1);
                loop {
                    if v.len() == v.capacity() { v.reserve(1 << 16) }
                    let r = crate::sys(0, 0, v.as_mut_ptr().add(v.len()) as usize, v.capacity() - v.len(), 0, 0, 0);
                    if r <= 0 { break }
                    v.set_len(v.len() + r as usize);
                }
                String::from_utf8(v).map_err(|_| ())
            }
        }
    }
    #[cfg(feature = "map")]
    pub mod collections { #[allow(deprecated)] pub type HashMap<K, V> = hashbrown::HashMap<K, V, core::hash::BuildHasherDefault<core::hash::SipHasher>>; }
}
