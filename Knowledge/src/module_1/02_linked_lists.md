# 1.2 Linked Lists

> **Core Concept**: On paper, linked lists promise \\( O(1) \\) middle insertion and deletion. On modern CPUs, heap-allocated linked lists pay a brutal tax: **serial pointer chasing** defeats hardware prefetchers, **node padding + allocator headers** bloat memory by 6×–8×, and **fragmented allocations** stall the pipeline on cold cache misses.

---

## Why Pointer Chasing Kills Hardware Prefetchers

When iterating over a `std::vector<int32_t>` or `Vec<i32>`, the CPU sees a predictable linear stride (`+4` bytes) and streams upcoming 64-byte cache lines into L1 *before* your loop reaches them. Even better, the out-of-order execution engine can issue multiple independent loads in flight simultaneously.

A pointer-based linked list breaks both mechanisms at once:

1. **Serial data dependency**: To know the memory address of `node[i + 1]`, the CPU *must* finish loading `node[i]->next` first. There is no stride pattern for the hardware prefetcher to detect, and no address to load in parallel.
2. **Heap fragmentation**: Each `new Node` / `Box::new(Node)` calls the global allocator separately. Over a long-running process with interleaved allocations and frees, logically adjacent nodes scatter across unrelated 64-byte cache lines—and even different 4 KB virtual memory pages (causing **TLB misses**).
3. **Massive per-element memory overhead**: Storing a single 4-byte `i32` in a singly linked node requires:
   - `4` bytes for `value`
   - `4` bytes of alignment padding (so the 8-byte `next` pointer is 8-byte aligned)
   - `8` bytes for `next` (`16` bytes total for `Node`)
   - Plus `8–16` bytes of allocator chunk metadata/rounding per heap block (`24–32` bytes total per `i32`!)

![Contiguous Array vs. Heap Linked List: Cache-Line Packing vs. Pointer Chasing](../assets/linked_list_pointer_chasing.svg)

For \\( N \\) 4-byte integers with cache-line size \\( B = 64 \\) bytes and main-memory latency \\( L_{\text{RAM}} \\), compare worst-case cold traversal:

\\[
\text{Array Cache Lines} = \left\lceil \frac{4N}{64} \right\rceil = \left\lceil \frac{N}{16} \right\rceil \quad \text{(streamed in parallel by prefetcher)}
\\]

\\[
\text{Linked List Latency} \approx N \cdot L_{\text{RAM}} \quad \text{(dependent serial load chain, } 16\times \text{ more cache lines)}
\\]

Even a "theoretically slower" \\( O(N) \\) shift inside a contiguous `Vec` often beats a "theoretically \\( O(1) \\)" linked-list insertion once you include the \\( O(N) \\) pointer-chasing walk needed to reach the insertion spot!

---

## C++20 vs. Rust Memory Comparison

> **Predict Before You Read**: In Rust, `next` has type `Option<Box<Node>>` instead of a nullable raw pointer `Node*`. Does wrapping `Box<Node>` in `Option<...>` make Rust's `Node` bigger than C++'s 16-byte `Node`—and what happens when you drop a 1,000,000-node list?

- **Identical 16-byte node layout**: Thanks to **null-pointer niche optimization**, `size_of::<Option<Box<Node>>>() == 8` bytes (`None` is stored as `0x0`). Both C++ (`int32_t + 4B pad + unique_ptr<Node>`) and Rust (`i32 + 4B pad + Option<Box<Node>>`) compile to **16 bytes per node**.
- **Stack-overflow hazard on destruction**: Both default `~Node()` in C++ (`std::unique_ptr<Node>`) and default derived `Drop` in Rust recurse down `next` one stack frame per node—destroying a list of \\( 10^6 \\) nodes can blow the thread stack! Production lists in *both* languages write an **iterative destructor / `Drop`** that unlinks nodes in a `while` loop.

### C++20 (`Node` Padding, Non-Contiguous Heap Layout & Iterative Destructor)

```cpp
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <memory>
#include <vector>

struct Node {
    int32_t value;
    std::unique_ptr<Node> next;  // 8B pointer -> forces 4B padding after `value`
};

struct SinglyLinkedList {
    std::unique_ptr<Node> head;

    void push_front(int32_t v) {
        head = std::make_unique<Node>(Node{v, std::move(head)});
    }

    // Iterative destructor avoids O(N) recursion stack overflow on deep lists
    ~SinglyLinkedList() {
        while (head) {
            head = std::move(head->next);
        }
    }
};

int main() {
    static_assert(sizeof(Node) == 16);
    static_assert(alignof(Node) == 8);
    static_assert(offsetof(Node, value) == 0);
    static_assert(offsetof(Node, next) == 8);  // 4 bytes of silent padding at [4..8)

    SinglyLinkedList list;
    for (int32_t i = 0; i < 4; ++i) {
        list.push_front(i * 10);
    }

    // Compare physical spacing: each heap node is at least 16B+ allocator chunk apart
    const auto a0 = reinterpret_cast<std::uintptr_t>(list.head.get());
    const auto a1 = reinterpret_cast<std::uintptr_t>(list.head->next.get());
    const auto node_gap = (a0 > a1) ? (a0 - a1) : (a1 - a0);
    assert(node_gap >= sizeof(Node));

    // Contrast with contiguous std::vector<int32_t>: exact 4-byte stride
    std::vector<int32_t> vec{30, 20, 10, 0};
    const auto vec_stride = reinterpret_cast<std::uintptr_t>(&vec[1]) -
                            reinterpret_cast<std::uintptr_t>(&vec[0]);
    assert(vec_stride == 4);

    // Traverse list and verify sum matches vector
    int64_t sum = 0;
    for (const Node* cur = list.head.get(); cur != nullptr; cur = cur->next.get()) {
        sum += cur->value;
    }
    assert(sum == 60);

    std::cout << "C++ sizeof(Node)=" << sizeof(Node) << "B (4x i32 payload), "
              << "node_gap=" << node_gap << "B vs vec_stride=" << vec_stride << "B\n";
    return 0;
}
```

### Rust (`Option<Box<Node>>` Niche Optimization & Iterative `Drop`)

```rust
use std::mem::{align_of, size_of};

struct Node {
    value: i32,
    next: Option<Box<Node>>, // 8B via null-pointer niche optimization
}

struct SinglyLinkedList {
    head: Option<Box<Node>>,
}

impl SinglyLinkedList {
    fn new() -> Self {
        Self { head: None }
    }

    fn push_front(&mut self, value: i32) {
        let next = self.head.take();
        self.head = Some(Box::new(Node { value, next }));
    }
}

// Iterative Drop prevents stack overflow when freeing long lists
impl Drop for SinglyLinkedList {
    fn drop(&mut self) {
        let mut cur = self.head.take();
        while let Some(mut node) = cur {
            cur = node.next.take();
        }
    }
}

fn main() {
    // Niche optimization keeps Option<Box<Node>> at 8 bytes -> Node stays 16 bytes
    assert_eq!(size_of::<Option<Box<Node>>>(), 8);
    assert_eq!(size_of::<Node>(), 16);
    assert_eq!(align_of::<Node>(), 8);

    let mut list = SinglyLinkedList::new();
    for i in 0..4 {
        list.push_front(i * 10);
    }

    // Compare physical spacing of adjacent heap nodes vs. contiguous Vec<i32>
    let n0 = list.head.as_deref().unwrap();
    let n1 = n0.next.as_deref().unwrap();
    let a0 = (n0 as *const Node) as usize;
    let a1 = (n1 as *const Node) as usize;
    let node_gap = a0.abs_diff(a1);
    assert!(node_gap >= size_of::<Node>());

    let vec = vec![30i32, 20, 10, 0];
    let vec_stride = (&vec[1] as *const i32 as usize) - (&vec[0] as *const i32 as usize);
    assert_eq!(vec_stride, 4);

    let mut sum: i64 = 0;
    let mut cur = list.head.as_deref();
    while let Some(node) = cur {
        sum += node.value as i64;
        cur = node.next.as_deref();
    }
    assert_eq!(sum, 60);

    println!(
        "Rust size_of::<Node>()={}B (4x i32 payload), node_gap={}B vs vec_stride={}B",
        size_of::<Node>(),
        node_gap,
        vec_stride
    );
}
```

---

## Rare Valid Use Cases (Where This Shows Up in Real Systems)

Heap-allocated singly/doubly linked lists (`std::list`, `std::collections::LinkedList`) are almost never the right default—prefer `std::vector` / `Vec` or `std::deque` / `VecDeque`. The exceptions are narrow and specific:

1. **Intrusive linked lists in OS kernels & embedded runtimes** (e.g., Linux `struct list_head`): the `prev`/`next` links live *inside* an already-allocated task or buffer struct, so linking/unlinking requires **zero heap allocation** and never fails under OOM.
2. **Allocator free lists**: memory allocators thread a `next` pointer directly inside the bytes of *already freed* memory blocks—zero extra space overhead!
3. **\\( O(1) \\) list splicing & strict pointer stability**: when you already hold a direct handle/node pointer (such as a hash-map bucket pointing into an LRU eviction list) and must unlink or splice across lists in \\( O(1) \\) without ever invalidating references to other nodes. *(Even here, many high-performance systems replace heap nodes with a contiguous **arena / `Vec<Node>` indexed by `u32`** to recover cache locality!)*
