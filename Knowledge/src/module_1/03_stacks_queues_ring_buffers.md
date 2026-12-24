# 1.3 Stacks, Queues & Ring Buffers

> **Core Concept**: Stacks are trivial on contiguous arrays (`push_back`/`pop_back` at the tail), while naive array queues pay \\( O(N) \\) shifting on `pop_front` and linked-list queues pay pointer chasing + heap allocation on every push. A **fixed-capacity ring buffer** gives \\( O(1) \\) FIFO operations inside one flat, zero-allocation contiguous array using wrap-around index arithmetic.

---

## Why Ring Buffers Win in Memory

- **Stack (LIFO)**: Appending and removing only from the end of `std::vector<T>` / `Vec<T>` touches the hot tail cache line in \\( O(1) \\) with zero element movement.
- **Naive Array Queue (FIFO)**: Removing index `0` forces `memmove` of all \\( N - 1 \\) remaining elements—\\( O(N) \\) per pop.
- **Circular Ring Buffer (FIFO)**: Instead of shifting elements toward index `0`, we move a **`head` index forward** and wrap around to index `0` when reaching the end of the fixed array!

![Fixed-Capacity Ring Buffer Wrap-Around Layout](../assets/ring_buffer_layout.svg)

---

## Power-of-Two Bitmask Arithmetic

For an arbitrary capacity \\( C \\), wrapping an index requires integer division (`(idx + 1) % C`), which compiles to a `DIV` instruction taking **15–40 clock cycles** on modern CPUs.

When we restrict capacity to a power of two (\\( C = 2^k \\), enforced at compile time!), modulo reduces to a **single-cycle bitwise AND** with `MASK = C - 1`:

\\[
(i + 1) \bmod 2^k \equiv (i + 1) \mathbin{\\&} (2^k - 1)
\\]

And the next write slot (`tail`) is computed directly from `head` and `len`:

\\[
\text{tail} = (\text{head} + \text{len}) \mathbin{\\&} (C - 1)
\\]

Tracking `(head, len)` instead of `(head, tail)` also avoids the classic ambiguity between "empty" (`head == tail`) and "full" (`head == tail`), allowing us to use **100% of all \\( C \\) slots** without wasting a sentinel slot!

---

## C++20 vs. Rust Memory Comparison

> **Predict Before You Read**: If a `RingBuffer<int32_t, 8>` holds `std::array<int32_t, 8>` (32 bytes) plus `std::size_t head` (8 bytes) and `std::size_t len` (8 bytes), what is `sizeof` in C++ and Rust—and how many 64-byte cache lines does the **entire queue** occupy?

Both C++ `RingBuffer<int32_t, 8>` and Rust `RingBuffer<8>` occupy **48 bytes inline on the stack** (`32B data + 16B metadata`)—meaning the **entire 8-element queue fits inside a single 64-byte L1 cache line** with **zero heap allocations**!

*(Note: For generic non-`Copy` types in Rust, production ring buffers use `[MaybeUninit<T>; N]` with a custom `Drop` so empty slots never require `Default` initialization. For `i32`, `[i32; N]` keeps zero `unsafe` code and the exact same 48-byte layout.)*

### C++20 (`RingBuffer<T, N>` with Compile-Time Power-of-Two Check)

```cpp
#include <array>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>

template <typename T, std::size_t N>
class RingBuffer {
    static_assert(N > 0 && (N & (N - 1)) == 0, "Capacity N must be a power of two");
    static constexpr std::size_t MASK = N - 1;

    std::array<T, N> buf_{};
    std::size_t head_ = 0;
    std::size_t len_ = 0;

public:
    bool push(T value) {
        if (len_ == N) return false;  // Full: reject without heap allocation
        const std::size_t tail = (head_ + len_) & MASK;
        buf_[tail] = value;
        ++len_;
        return true;
    }

    std::optional<T> pop() {
        if (len_ == 0) return std::nullopt;
        T value = buf_[head_];
        head_ = (head_ + 1) & MASK;
        --len_;
        return value;
    }

    std::size_t len() const { return len_; }
    std::size_t head() const { return head_; }
    const T* data() const { return buf_.data(); }
};

int main() {
    RingBuffer<int32_t, 8> rb;
    // 32B inline buffer + 8B head + 8B len = 48 bytes (fits in ONE 64B cache line!)
    static_assert(sizeof(rb) == 48);

    // Advance head to slot 6 to exercise wrap-around across boundary 7 -> 0
    for (int32_t i = 0; i < 6; ++i) {
        assert(rb.push(i));
        assert(rb.pop() == i);
    }
    assert(rb.head() == 6 && rb.len() == 0);

    // Push 4 elements: lands in physical slots [6, 7, 0, 1]
    for (int32_t v : {10, 20, 30, 40}) {
        assert(rb.push(v));
    }
    assert(rb.len() == 4);

    // Verify FIFO order across the wrap-around boundary
    assert(rb.pop() == 10);
    assert(rb.pop() == 20);
    assert(rb.pop() == 30);
    assert(rb.pop() == 40);
    assert(!rb.pop().has_value());

    // Verify full-capacity rejection (all 8 slots usable, 9th rejected)
    for (int32_t i = 0; i < 8; ++i) assert(rb.push(i));
    assert(!rb.push(999));

    std::cout << "C++ sizeof(RingBuffer<int32_t, 8>)=" << sizeof(rb)
              << "B (inline, 0 heap allocs), final head=" << rb.head() << "\n";
    return 0;
}
```

### Rust (`RingBuffer<const N: usize>` with Const Generics & Bitmask Wrap)

```rust
use std::mem::size_of;

struct RingBuffer<const N: usize> {
    buf: [i32; N],
    head: usize,
    len: usize,
}

impl<const N: usize> RingBuffer<N> {
    const MASK: usize = {
        assert!(N > 0 && (N & (N - 1)) == 0, "Capacity N must be a power of two");
        N - 1
    };

    fn new() -> Self {
        let _ = Self::MASK; // Enforce compile-time power-of-two assertion
        Self {
            buf: [0; N],
            head: 0,
            len: 0,
        }
    }

    fn push(&mut self, value: i32) -> bool {
        if self.len == N {
            return false; // Full: bounded memory, zero heap allocation
        }
        let tail = (self.head + self.len) & Self::MASK;
        self.buf[tail] = value;
        self.len += 1;
        true
    }

    fn pop(&mut self) -> Option<i32> {
        if self.len == 0 {
            return None;
        }
        let value = self.buf[self.head];
        self.head = (self.head + 1) & Self::MASK;
        self.len -= 1;
        Some(value)
    }
}

fn main() {
    let mut rb = RingBuffer::<8>::new();
    // 32B inline array + 8B head + 8B len = 48 bytes (identical to C++!)
    assert_eq!(size_of::<RingBuffer<8>>(), 48);

    // Advance head to slot 6 to test physical wrap-around 7 -> 0
    for i in 0..6 {
        assert!(rb.push(i));
        assert_eq!(rb.pop(), Some(i));
    }
    assert_eq!(rb.head, 6);
    assert_eq!(rb.len, 0);

    // Push 4 elements into physical slots [6, 7, 0, 1]
    for v in [10, 20, 30, 40] {
        assert!(rb.push(v));
    }
    assert_eq!(rb.len, 4);

    // Verify FIFO order across wrap-around boundary
    assert_eq!(rb.pop(), Some(10));
    assert_eq!(rb.pop(), Some(20));
    assert_eq!(rb.pop(), Some(30));
    assert_eq!(rb.pop(), Some(40));
    assert_eq!(rb.pop(), None);

    // All 8 slots usable; 9th push rejected
    for i in 0..8 {
        assert!(rb.push(i));
    }
    assert!(!rb.push(999));

    println!(
        "Rust size_of::<RingBuffer<8>>()={}B (inline, 0 heap allocs), final head={}",
        size_of::<RingBuffer<8>>(),
        rb.head
    );
}
```

---

## Where This Shows Up in Real Systems

1. **Linux `io_uring` & high-speed networking (DPDK)**: submission and completion queues are lock-free power-of-two ring buffers shared directly between kernel/NIC hardware and user space—zero per-packet heap allocations.
2. **Audio DSP & telemetry buffers**: fixed memory footprint guarantees deterministic latency with no allocator pauses.
3. **Rust `std::collections::VecDeque<T>`**: a growable heap-backed ring buffer (doubling power-of-two capacity) that gives \\( O(1) \\) `push_front`, `push_back`, `pop_front`, and `pop_back` in contiguous memory. *(In multithreaded lock-free SPSC rings, producers and consumers pad `head` and `tail` onto **separate 64-byte cache lines** using `alignas(64)` / `#[repr(align(64))]` to prevent **false sharing**!)*
