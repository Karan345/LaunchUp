# Theme, Code & MathJax Verification

This page locks and verifies the **Day 2** visual and toolchain baseline:
- **Theme**: `navy` default and dark theme (`Knowledge/book.toml`)
- **Dual-language highlighting & CI compilation**: `cpp` (`g++ -std=c++20 -O2`) and `rust` (`rustc -O`)
- **MathJax 2.7.1**: inline `\\( ... \\)` and display `\\[ ... \\]` equations

---

## 1. Core Concept: Contiguous Descriptor Layout

On 64-bit platforms, both C++ `std::vector<int32_t>` and Rust `Vec<i32>` occupy **24 bytes on the stack** (three 64-bit words) pointing to one contiguous heap buffer where adjacent elements are separated by exactly `sizeof(int32_t) = 4` bytes:

```text
Stack Frame (24 bytes)                      Heap Buffer (contiguous 4-byte stride)
+-----------------------------------+       +------+------+------+------+
| ptr (8B)  | len/end (8B) | cap (8B)| ----> |  10  |  20  |  30  |  40  |
+-----------------------------------+       +------+------+------+------+
                                             +0     +4     +8     +12 (bytes)
```

*(Note: libstdc++ `std::vector` stores three pointers `begin`, `finish`, `end_of_storage`, while Rust `Vec` stores `(ptr, cap, len)` — identical 24-byte stack footprint and identical contiguous heap layout.)*

---

## 2. Dual-Language Code Block Test (C++20 vs. Rust)

### C++20 (`std::vector<int32_t>`)

```cpp
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    std::vector<int32_t> values{10, 20, 30, 40};

    // 24-byte stack descriptor on 64-bit systems (begin, end, end_of_storage)
    assert(sizeof(values) == 3 * sizeof(void*));

    // Contiguous 4-byte stride in heap memory
    const auto addr0 = reinterpret_cast<std::uintptr_t>(&values[0]);
    const auto addr1 = reinterpret_cast<std::uintptr_t>(&values[1]);
    assert(addr1 - addr0 == sizeof(int32_t));

    std::cout << "C++ sizeof(vector<int32_t>) = " << sizeof(values)
              << " bytes, stride = " << (addr1 - addr0) << " bytes\n";
    return 0;
}
```

### Rust (`Vec<i32>`)

```rust
use std::mem::{align_of, size_of};

fn main() {
    let values: Vec<i32> = vec![10, 20, 30, 40];

    // 24-byte stack descriptor on 64-bit systems (ptr, cap, len)
    assert_eq!(size_of::<Vec<i32>>(), 3 * size_of::<usize>());
    assert_eq!(align_of::<Vec<i32>>(), align_of::<usize>());

    // Contiguous 4-byte stride in heap memory
    let addr0 = &values[0] as *const i32 as usize;
    let addr1 = &values[1] as *const i32 as usize;
    assert_eq!(addr1 - addr0, size_of::<i32>());

    println!(
        "Rust size_of::<Vec<i32>>() = {} bytes, stride = {} bytes",
        size_of::<Vec<i32>>(),
        addr1 - addr0
    );
}
```

---

## 3. MathJax Equation Test

### Inline Math
With a standard 64-byte cache line \\( B = 64 \\) bytes and element size \\( s = \text{sizeof}(\text{int32\\_t}) = 4 \\) bytes, a single cache-line fetch loads \\( \lfloor B / s \rfloor = 16 \\) contiguous elements at once, giving amortized insertion cost \\( O(1) \\) under doubling growth.

### Display Math — Amortized Doubling Growth
When a dynamic array doubles its capacity at powers of two \\( 1, 2, 4, \dots, 2^k \\) up to \\( n \\) insertions, the total element copies plus writes satisfy:

\\[
T(n) = n + \sum_{i=0}^{\lfloor \log_2 n \rfloor} 2^i < n + 2n = 3n \implies \frac{T(n)}{n} < 3 = O(1)
\\]

### Display Math — Implicit Binary Heap Indexing
For a 0-indexed contiguous binary heap stored in an array \\( A[0 \dots n-1] \\), parent and child positions require zero pointer indirection:

\\[
\text{parent}(i) = \left\lfloor \frac{i - 1}{2} \right\rfloor, \qquad \text{left}(i) = 2i + 1, \qquad \text{right}(i) = 2i + 2
\\]
