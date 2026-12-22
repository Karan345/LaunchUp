# 1.1 Arrays & `Vec` / `std::vector`

> **Core Concept**: Contiguous dynamic arrays (`std::vector<T>` in C++, `Vec<T>` in Rust) are the default workhorse of high-performance systems because they pair **\\( O(1) \\) amortized append** with **zero pointer chasing** and 100% cache-line utilization.

---

## Memory Layout: Fixed Stack Descriptor + Contiguous Heap Buffer

A fixed-size stack array (`std::array<int32_t, 4>` / `[i32; 4]`) lives inline on the stack with zero indirection (`16` bytes total). When the length must grow at runtime, both C++ `std::vector<T>` and Rust `Vec<T>` place a **24-byte descriptor** on the stack pointing to a single contiguous heap allocation:

- **C++ (`libstdc++` `std::vector<T>`)**: stores three 8-byte pointers `(begin, finish, end_of_storage)` where `size = finish - begin` and `capacity = end_of_storage - begin`.
- **Rust (`Vec<T>`)**: stores `(ptr: NonNull<T>, cap: usize, len: usize)`.

![Dynamic Array Growth: Reallocation and Pointer Invalidation](../assets/vec_reallocation.svg)

---

## Capacity vs. Length & Amortized Geometric Growth

Separating **length** (initialized elements) from **capacity** (allocated slots) avoids calling the heap allocator on every push. When `len == cap`, the container allocates a larger contiguous block (typically growth factor \\( \alpha = 2 \\)), moves existing elements into the new block, and frees the old block.

For \\( n \\) pushes starting from capacity \\( 1 \\) with doubling growth (\\( 1 \to 2 \to 4 \to \dots \to 2^k \\) where \\( 2^{k-1} < n \le 2^k \\)):

\\[
\text{Total Element Copies} = \sum_{i=0}^{k-1} 2^i = 2^k - 1 < 2n
\\]

\\[
\text{Amortized Cost per Push} = \frac{n + \text{Copies}}{n} < 3 = O(1)
\\]

### Subtle Real-World Differences: C++ vs. Rust

| Behavior | C++20 (`std::vector<int32_t>`, `libstdc++`) | Rust (`Vec<i32>`) |
| :--- | :--- | :--- |
| **Empty allocation** | Zero heap allocation (`data() == nullptr`, `cap == 0`) | Zero heap allocation (`cap == 0`, dangling aligned non-null ptr) |
| **Growth sequence** | `0 → 1 → 2 → 4 → 8 → 16 → 32` | `0 → 4 → 8 → 16 → 32` *(skips tiny caps 1 & 2)* |
| **Pointer invalidation** | Old `T*` / `T&` silently dangle after reallocation (**UB**) | Borrow checker rejects `push()` while any `&v[i]` is alive (**compile error**) |
| **Pre-allocation API** | `v.reserve(n)` | `Vec::with_capacity(n)` / `v.reserve(n)` |

---

## C++20 vs. Rust Memory Comparison

> **Predict Before You Read**: Pushing 32 `i32` values into an empty `std::vector<int32_t>` triggers **6** heap reallocations (`0→1→2→4→8→16→32`). How many heap reallocations does Rust's `Vec<i32>` trigger for the exact same 32 pushes—and why?

Both programs below verify three hardware guarantees:
1. Exact **24-byte stack footprint** (`sizeof == 24`).
2. **Reallocation pointer movement**: without pre-allocation, `data()` / `as_ptr()` moves to new heap addresses as capacity grows.
3. **Zero reallocations with pre-allocation**: calling `reserve(32)` / `Vec::with_capacity(32)` pins the heap address for all 32 pushes and preserves a strict 4-byte contiguous stride.

### C++20 (`std::vector<int32_t>` Reallocation & `reserve`)

```cpp
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    static_assert(sizeof(std::vector<int32_t>) == 24);

    // 1. Unreserved growth: observe capacity doubling and heap pointer relocation
    std::vector<int32_t> growing;
    assert(growing.data() == nullptr && growing.capacity() == 0);

    int reallocations = 0;
    const int32_t* prev_ptr = growing.data();
    for (int32_t i = 0; i < 32; ++i) {
        growing.push_back(i);
        if (growing.data() != prev_ptr) {
            ++reallocations;
            prev_ptr = growing.data();
        }
    }
    assert(reallocations >= 5);  // 0->1->2->4->8->16->32 on libstdc++
    assert(growing.size() == 32 && growing.capacity() >= 32);

    // 2. Pre-allocated growth: single heap allocation, zero pointer invalidation
    std::vector<int32_t> reserved;
    reserved.reserve(32);
    const int32_t* pinned_ptr = reserved.data();
    for (int32_t i = 0; i < 32; ++i) {
        reserved.push_back(i);
        assert(reserved.data() == pinned_ptr);
    }

    // 3. Contiguous 4-byte stride guarantees 16 elements per 64-byte cache line
    const auto stride = reinterpret_cast<std::uintptr_t>(&reserved[1]) -
                        reinterpret_cast<std::uintptr_t>(&reserved[0]);
    assert(stride == sizeof(int32_t));

    std::cout << "C++ reallocations=" << reallocations
              << ", reserved_cap=" << reserved.capacity()
              << ", stride=" << stride << "B\n";
    return 0;
}
```

### Rust (`Vec<i32>` Minimum Capacity, Reallocation & `with_capacity`)

```rust
use std::mem::size_of;

fn main() {
    assert_eq!(size_of::<Vec<i32>>(), 24);

    // 1. Unreserved growth: Vec::new() does not allocate until first push (cap jumps 0 -> 4)
    let mut growing: Vec<i32> = Vec::new();
    assert_eq!(growing.capacity(), 0);

    let mut reallocations = 0;
    let mut prev_cap = growing.capacity();
    let mut prev_ptr = growing.as_ptr();

    for i in 0..32 {
        growing.push(i);
        if growing.capacity() != prev_cap {
            reallocations += 1;
            prev_cap = growing.capacity();
            prev_ptr = growing.as_ptr();
        }
    }
    assert_eq!(prev_ptr, growing.as_ptr());
    assert!(reallocations >= 4); // 0 -> 4 -> 8 -> 16 -> 32 in Rust std
    assert_eq!(growing.len(), 32);

    // 2. Pre-allocated growth: single heap allocation, heap address never changes
    let mut reserved: Vec<i32> = Vec::with_capacity(32);
    let pinned_ptr = reserved.as_ptr();
    for i in 0..32 {
        reserved.push(i);
        assert_eq!(reserved.as_ptr(), pinned_ptr);
    }

    // 3. Contiguous 4-byte stride guarantees 16 elements per 64-byte cache line
    let stride = (&reserved[1] as *const i32 as usize) - (&reserved[0] as *const i32 as usize);
    assert_eq!(stride, size_of::<i32>());

    println!(
        "Rust reallocations={}, reserved_cap={}, stride={}B",
        reallocations,
        reserved.capacity(),
        stride
    );
}
```

---

## Key Takeaway

Reach for `std::vector` / `Vec` **first**—even when a textbook suggests a linked list or tree. Whenever you know an upper bound on \\( n \\) ahead of time, call `reserve(n)` / `Vec::with_capacity(n)` to collapse \\( O(\log n) \\) reallocations and element copies down to **one single allocation**.

## Where This Shows Up in Real Systems

- **Columnar databases & analytics engines (DuckDB, Apache Arrow)**: store millions of values in contiguous typed arrays so SIMD instructions (`AVX2`/`NEON`) scan 8–16 integers per clock cycle.
- **Game engines & ECS (Entity Component Systems)**: pack active component arrays contiguously (`Vec<Transform>`, `Vec<Velocity>`) so frame updates saturate L1/L2 bandwidth instead of chasing object pointers.
