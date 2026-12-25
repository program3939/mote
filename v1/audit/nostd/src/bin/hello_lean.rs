#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    text("Hello, world!\n");
}
