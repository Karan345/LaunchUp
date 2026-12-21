# 0.3 Stack, Heap & Memory Layout

> **Core Concept**: C++ `std::unique_ptr<T>` / references and Rust `Box<T>` / borrows compile down to the **exact same bytes** on the stack and heap—the difference is whether ownership transfer and aliasing rules are enforced at runtime convention or at compile time.

---

## Stack vs. Heap at the Hardware Level

Every running thread owns a contiguous **stack** (typically 1–8 MB) and shares the process **heap** managed by the system allocator (`malloc`/`free` or `jemalloc`/`mimalloc`):

| Property | Stack | Heap |
| :--- | :--- | :--- |
| **Allocation cost** | 1 instruction (`sub rsp, N`) | Allocator search + metadata bookkeeping |
| **Lifetime** | Strictly LIFO (lexical scope) | Arbitrary (until destructor / `drop` frees it) |
| **Cache locality** | Extremely hot (top of stack stays in L1) | Scattered unless allocated contiguously |
| **Size requirement** | Known at compile time (`sizeof(T)`) | Dynamic at runtime |

---

## Same Memory Layout, Different Ownership Guarantees

Consider moving ownership of a single heap-allocated 64-bit integer (`42`) from variable `a` to variable `b`, and then creating a reference/borrow `r` to `b`:

![Stack to Heap Ownership Move and Zero-Copy Borrow](../assets/stack_heap_ownership.svg)

```text
BEFORE MOVE                                  AFTER MOVE (b takes ownership; r borrows b)
Stack Frame              Heap                Stack Frame                  Heap
+----------------+       +------------+      +-------------------+        +------------+
| a: 0x7f00_1000 | ----> | 42 (i64)   |      | a: [C++: nullptr] |        | 42 (i64)   |
+----------------+       +------------+      |    [Rust: moved!] |   +--> +------------+
                                             +-------------------+   |
                                             | b: 0x7f00_1000    | --+
                                             +-------------------+   |
                                             | r: 0x7f00_1000    | --+ (const T& / &i64)
                                             +-------------------+
```

Look closely at what happens to the **bytes** during the move:

1. **Zero heap copies**: The `42` sitting at `0x7f00_1000` never moves in RAM. Only the 8-byte pointer is copied on the stack from `a` to `b`.
2. **C++ `std::move(a)`**: Writes `nullptr` back into `a` so `~unique_ptr()` won't double-free at scope exit. The variable `a` remains in scope—accidentally dereferencing `*a` compiles cleanly and triggers **Undefined Behavior** at runtime.
3. **Rust `let b = a;`**: Copies the 8-byte pointer into `b` and marks `a` **statically uninitialized** in the compiler's borrow checker. No `nullptr` write is needed, `drop` runs only once (for `b`), and any use of `a` fails to compile.
4. **References vs. Borrows**: Both C++ `const int64_t&` and Rust `&i64` / `&mut i64` compile to a single 8-byte pointer (`sizeof == 8`). Because Rust guarantees `&mut T` has **no active aliases** (Aliasing XOR Mutability), LLVM can emit `noalias` hints and keep values in CPU registers across stores.

---

## C++20 vs. Rust Memory Comparison

### C++20 (`std::unique_ptr`, `std::move`, and Reference Aliasing)

```cpp
#include <cassert>
#include <cstdint>
#include <iostream>
#include <memory>
#include <utility>

int main() {
    // 1. Value directly on the stack (8 bytes, zero heap allocation)
    int64_t stack_val = 42;
    static_assert(sizeof(stack_val) == 8);

    // 2. Single-owner heap allocation (8-byte pointer on stack -> 8 bytes on heap)
    auto a = std::make_unique<int64_t>(42);
    static_assert(sizeof(a) == sizeof(void*));
    const auto original_heap_addr = reinterpret_cast<std::uintptr_t>(a.get());

    // 3. Move transfers the 8-byte pointer; heap object does NOT move
    auto b = std::move(a);
    assert(a == nullptr);  // C++ leaves moved-from owner as runtime nullptr
    assert(reinterpret_cast<std::uintptr_t>(b.get()) == original_heap_addr);

    // 4. Reference borrows the exact same heap address with zero copy
    const int64_t& borrow = *b;
    assert(reinterpret_cast<std::uintptr_t>(&borrow) == original_heap_addr);
    assert(borrow == stack_val);

    std::cout << "C++ sizeof(unique_ptr)=" << sizeof(b)
              << "B, heap_addr preserved=0x" << std::hex << original_heap_addr << "\n";
    return 0;
}
```

### Rust (`Box<T>`, Compile-Time Move, and Non-Aliasing Borrows)

```rust
use std::mem::size_of;

fn main() {
    // 1. Value directly on the stack (8 bytes, zero heap allocation)
    let stack_val: i64 = 42;
    assert_eq!(size_of::<i64>(), 8);

    // 2. Single-owner heap allocation (8-byte non-null pointer on stack -> 8 bytes on heap)
    let a: Box<i64> = Box::new(42);
    assert_eq!(size_of::<Box<i64>>(), size_of::<usize>());
    // Option<Box<i64>> also stays 8 bytes thanks to null-pointer niche optimization!
    assert_eq!(size_of::<Option<Box<i64>>>(), size_of::<usize>());

    let original_heap_addr = (&*a as *const i64) as usize;

    // 3. Move transfers ownership statically; heap object does NOT move
    let b = a;
    // Using `a` here would be a compile-time error (E0382: borrow of moved value)
    assert_eq!((&*b as *const i64) as usize, original_heap_addr);

    // 4. Shared borrow points to the exact same heap address with zero copy
    let borrow: &i64 = &b;
    assert_eq!((borrow as *const i64) as usize, original_heap_addr);
    assert_eq!(*borrow, stack_val);

    println!(
        "Rust size_of::<Box<i64>>()={}B, heap_addr preserved=0x{:x}",
        size_of::<Box<i64>>(),
        original_heap_addr
    );
}
```

---

## Bonus Hardware Detail: Niche Optimization

Because a Rust `Box<T>` can **never** be null, `Option<Box<i64>>` represents `None` using the `0x0` bit pattern—so `size_of::<Option<Box<i64>>>() == 8` bytes (the same size as a raw pointer, zero tag overhead). In contrast, C++ `std::optional<std::unique_ptr<int64_t>>` requires a separate `bool` flag plus padding, growing to **16 bytes** (`sizeof == 16`).
