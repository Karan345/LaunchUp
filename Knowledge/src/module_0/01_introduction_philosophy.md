# 0.1 Introduction & Philosophy

> **Core Concept**: Hardware-first mental models beat rote memorization because every classic data structure is an answer to physical memory constraints—alignment, cache lines, and indirection cost.

---

## Why Abstract Memorization Breaks Down

Most Data Structures & Algorithms courses teach under the **RAM (Random Access Machine)** model: memory is an infinite array of uniform cells, and reading any cell costs exactly \\( 1 \\) unit of time. Under that abstraction, it is easy to treat linked lists, trees, and hash maps as interchangeable templates to memorize for interviews.

Real silicon looks nothing like the RAM model:

1. **Memory is fetched in 64-byte cache lines**, not individual bytes or objects.
2. **Alignment dictates byte offsets**: an 8-byte `uint64_t` / `u64` must start at an address divisible by 8, or the compiler inserts silent **padding bytes**.
3. **Indirection stalls the pipeline**: chasing pointers across scattered heap addresses defeats the CPU's hardware prefetcher.

When you picture *how bytes sit in RAM* before writing a single line of code, you stop memorizing recipes and start deriving the right structure from first principles.

---

## The Same Abstract Type, Two Different Memory Footprints

Consider a tiny record holding three fields: a 1-byte `tag`, an 8-byte `key`, and a 1-byte `flags` byte—only **10 bytes of actual payload**.

![Struct Padding Layout: 24-byte C++ vs. 16-byte Packed Rust](../assets/struct_padding_layout.svg)

```text
Naive Declaration Order (C++ default & Rust #[repr(C)]) — 24 bytes total:
+-----+---------------------+-----------------------+-------+---------------------+
| tag |    7 bytes pad      |       key (8B)        | flags |    7 bytes pad      |
+-----+---------------------+-----------------------+-------+---------------------+
0     1                     8                       16      17                    24

Packed Field Order (C++ reordered & Rust default repr(Rust)) — 16 bytes total:
+-----------------------+-----+-------+-------------+
|       key (8B)        | tag | flags | 6 bytes pad |
+-----------------------+-----+-------+-------------+
0                       8     9       10            16
```

With a 64-byte cache line \\( B = 64 \\), the packed 16-byte layout fits \\( \lfloor 64 / 16 \rfloor = 4 \\) complete records per cache line, whereas the 24-byte layout fits only \\( \lfloor 64 / 24 \rfloor = 2 \\) (plus a split third record straddling a cache-line boundary).

---

## C++20 vs. Rust Memory Layout Comparison

- **C++** guarantees that non-static data members with the same access control appear in memory in **exact declaration order**. If you declare `{ uint8_t tag; uint64_t key; uint8_t flags; }`, the compiler *cannot* reorder them—you pay 14 bytes of padding unless you manually order fields from largest alignment to smallest.
- **Rust** uses `repr(Rust)` by default, giving the compiler freedom to **automatically reorder fields** to minimize padding (`16` bytes automatically). When you need C/C++ ABI compatibility, `#[repr(C)]` locks fields into declaration order (`24` bytes).

### C++20 (`sizeof`, `alignof`, and `offsetof`)

```cpp
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>

// C++ preserves declaration order: 1B + 7B pad + 8B + 1B + 7B tail pad = 24B
struct PaddedRecord {
    uint8_t tag;
    uint64_t key;
    uint8_t flags;
};

// Reordering largest-alignment first eliminates 8 bytes of wasted padding: 16B
struct PackedRecord {
    uint64_t key;
    uint8_t tag;
    uint8_t flags;
};

int main() {
    static_assert(sizeof(PaddedRecord) == 24);
    static_assert(alignof(PaddedRecord) == 8);
    static_assert(offsetof(PaddedRecord, key) == 8);
    static_assert(offsetof(PaddedRecord, flags) == 16);

    static_assert(sizeof(PackedRecord) == 16);
    static_assert(alignof(PackedRecord) == 8);
    static_assert(offsetof(PackedRecord, tag) == 8);
    static_assert(offsetof(PackedRecord, flags) == 9);

    assert(sizeof(PaddedRecord) - sizeof(PackedRecord) == 8);
    std::cout << "C++ PaddedRecord=" << sizeof(PaddedRecord)
              << "B, PackedRecord=" << sizeof(PackedRecord) << "B\n";
    return 0;
}
```

### Rust (`repr(Rust)` auto-reordering vs. `#[repr(C)]`)

```rust
use std::mem::{align_of, offset_of, size_of};

// Default Rust layout: compiler reorders fields automatically -> 16 bytes
#[allow(dead_code)]
struct RustAutoRecord {
    tag: u8,
    key: u64,
    flags: u8,
}

// Explicit C/C++ layout: declaration order preserved -> 24 bytes
#[repr(C)]
#[allow(dead_code)]
struct CCompatRecord {
    tag: u8,
    key: u64,
    flags: u8,
}

fn main() {
    assert_eq!(size_of::<RustAutoRecord>(), 16);
    assert_eq!(align_of::<RustAutoRecord>(), 8);

    assert_eq!(size_of::<CCompatRecord>(), 24);
    assert_eq!(align_of::<CCompatRecord>(), 8);
    assert_eq!(offset_of!(CCompatRecord, key), 8);
    assert_eq!(offset_of!(CCompatRecord, flags), 16);

    println!(
        "RustAutoRecord={}B, CCompatRecord={}B",
        size_of::<RustAutoRecord>(),
        size_of::<CCompatRecord>()
    );
}
```

---

## Key Takeaway

Before analyzing an algorithm's Big-O complexity, inspect the **size, alignment, and contiguity** of the underlying node or record. Saving 8 bytes per struct across \\( 10^7 \\) elements saves **80 MB of RAM** and cuts memory bandwidth by **33%**—without changing a single asymptotic bound.
