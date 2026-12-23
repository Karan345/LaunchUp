# 2.1 Binary Heaps & Priority Queues

> **Core Concept**: A binary heap is our first non-linear structure—a **complete binary tree**—yet it uses **zero pointers**. By laying levels out sequentially in a flat `std::vector` / `Vec`, parent and child navigation becomes 1-cycle index arithmetic (`2i + 1`, `2i + 2`), eliminating 20 bytes of pointer/padding bloat per node and packing the top 4 tree levels into a **single 64-byte L1 cache line**.

---

## Zero-Pointer Tree Traversal in Contiguous Memory

In a classic pointer-based binary tree, every node holding a 4-byte `int32_t` / `i32` must also carry two 8-byte child pointers (`left` and `right`) plus 4 bytes of alignment padding:

- **Pointer-based tree node**: `4B value + 4B pad + 8B left + 8B right = 24 bytes` (plus 8–16B allocator chunk header = **32–40 bytes per integer**!).
- **Implicit binary heap slot**: **4 bytes per integer** — a **6×–10× memory reduction** with **zero per-node heap allocations**.

Because a binary heap is always a **complete binary tree** (every level filled left-to-right with no gaps), every node's index \\( i \in [0, n - 1] \\) uniquely determines its family:

\\[
\text{parent}(i) = \left\lfloor \frac{i - 1}{2} \right\rfloor \quad (i > 0), \qquad \text{left}(i) = 2i + 1, \qquad \text{right}(i) = 2i + 2
\\]

![Implicit Binary Min-Heap: Logical Tree to Zero-Pointer Contiguous Array](../assets/binary_heap_layout.svg)

Look at the cache-line math for 4-byte `i32` keys on a 64-byte cache line (\\( B = 64 \\)):
- Levels `0, 1, 2, 3` contain \\( 1 + 2 + 4 + 8 = 15 \\) nodes = **60 bytes** — the entire top 4 levels of the heap sit inside **one single L1 cache line**!
- Furthermore, siblings `left(i) = 2i + 1` and `right(i) = 2i + 2` are **physically adjacent** (`+4` bytes apart), so comparing the two children during `sift_down` never triggers a second cache miss.

---

## Floyd's \\( O(N) \\) Bottom-Up `heapify`

Inserting \\( N \\) elements one by one via `push` (`sift_up`) takes \\( O(N \log N) \\) worst-case time because the \\( N / 2 \\) leaves sit at the bottom and can each bubble up \\( \log_2 N \\) levels.

Building a heap **in place from an existing array** (Floyd's algorithm) runs `sift_down` backwards from the last internal node \\( \lfloor N / 2 \rfloor - 1 \\) down to `0`. Half of all nodes are leaves (height `0`, zero work!), a quarter have height `1`, an eighth have height `2`, and so on:

\\[
T(N) \le \sum_{h=0}^{\lfloor \log_2 N \rfloor} \left\lceil \frac{N}{2^{h+1}} \right\rceil \cdot h \le N \sum_{h=0}^{\infty} \frac{h}{2^{h+1}} = N = O(N)
\\]

That's why both C++ `std::make_heap` / `std::priority_queue(begin, end)` and Rust `BinaryHeap::from(vec)` build heaps in **linear \\( O(N) \\) time with zero extra allocations**.

---

## C++20 vs. Rust Memory Comparison

> **Predict Before You Read**: Why do both C++ `std::priority_queue<int32_t>` and Rust `std::collections::BinaryHeap<i32>` default to a **max-heap** backed by a contiguous vector—and why can a **4-ary (`d = 4`) heap** outperform a binary (`d = 2`) heap on modern CPUs even though it does more comparisons per level?

- Both standard libraries expose max-heaps over flat contiguous storage (`std::vector` in C++, `Vec` in Rust), so the memory layout is **100% identical** (`24`-byte stack descriptor + `4`-byte contiguous element stride).
- A **4-ary heap** (`children = 4i + 1 .. 4i + 4`) cuts tree height in half (\\( \log_4 N = \frac{1}{2} \log_2 N \\)), cutting the number of **cache-line misses** during `sift_down` in half—while all 4 contiguous children (`16` bytes) are fetched together in the **exact same 64-byte cache line**!

### C++20 (Zero-Pointer `MinHeap` with Floyd `heapify` vs. 24B Pointer Node)

```cpp
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <vector>

// Contrast: a traditional pointer-based binary tree node costs 24 bytes (6x an int32_t!)
struct PtrTreeNode {
    int32_t value;
    PtrTreeNode* left;
    PtrTreeNode* right;
};

class MinHeap {
    std::vector<int32_t> data_;

    void sift_up(std::size_t i) {
        while (i > 0) {
            const std::size_t parent = (i - 1) / 2;
            if (data_[i] >= data_[parent]) break;
            std::swap(data_[i], data_[parent]);
            i = parent;
        }
    }

    void sift_down(std::size_t i) {
        const std::size_t n = data_.size();
        while (true) {
            const std::size_t left = 2 * i + 1;
            const std::size_t right = 2 * i + 2;
            std::size_t smallest = i;
            if (left < n && data_[left] < data_[smallest]) smallest = left;
            if (right < n && data_[right] < data_[smallest]) smallest = right;
            if (smallest == i) break;
            std::swap(data_[i], data_[smallest]);
            i = smallest;
        }
    }

public:
    // Floyd's O(N) bottom-up heapify in place (zero extra heap allocations)
    static MinHeap from_vec(std::vector<int32_t> v) {
        MinHeap h;
        h.data_ = std::move(v);
        if (h.data_.size() > 1) {
            for (std::size_t i = h.data_.size() / 2; i-- > 0;) {
                h.sift_down(i);
            }
        }
        return h;
    }

    void push(int32_t val) {
        data_.push_back(val);
        sift_up(data_.size() - 1);
    }

    std::optional<int32_t> pop() {
        if (data_.empty()) return std::nullopt;
        const int32_t root = data_.front();
        data_.front() = data_.back();
        data_.pop_back();
        if (!data_.empty()) sift_down(0);
        return root;
    }

    const int32_t* raw_data() const { return data_.data(); }
    std::size_t len() const { return data_.size(); }
};

int main() {
    static_assert(sizeof(PtrTreeNode) == 24);
    static_assert(sizeof(int32_t) == 4);

    MinHeap heap = MinHeap::from_vec({14, 10, 9, 8, 7, 5, 3});
    assert(heap.len() == 7);

    // Adjacent siblings left(0)=1 and right(0)=2 are literally 4 bytes apart!
    const auto stride = reinterpret_cast<std::uintptr_t>(&heap.raw_data()[2]) -
                        reinterpret_cast<std::uintptr_t>(&heap.raw_data()[1]);
    assert(stride == sizeof(int32_t));

    heap.push(1);
    std::vector<int32_t> popped;
    while (auto v = heap.pop()) popped.push_back(*v);
    assert((popped == std::vector<int32_t>{1, 3, 5, 7, 8, 9, 10, 14}));

    std::cout << "C++ heap slot=" << sizeof(int32_t) << "B vs PtrTreeNode="
              << sizeof(PtrTreeNode) << "B (6x smaller), sibling_stride=" << stride << "B\n";
    return 0;
}
```

### Rust (Zero-Pointer `MinHeap` with Floyd `heapify` vs. 24B Pointer Node)

```rust
use std::mem::size_of;

// Contrast: even with Option<Box<_>> niche optimization, a pointer tree node is 24 bytes!
#[allow(dead_code)]
struct PtrTreeNode {
    value: i32,
    left: Option<Box<PtrTreeNode>>,
    right: Option<Box<PtrTreeNode>>,
}

struct MinHeap {
    data: Vec<i32>,
}

impl MinHeap {
    // Floyd's O(N) bottom-up heapify in place (reuses caller's Vec buffer)
    fn from_vec(data: Vec<i32>) -> Self {
        let mut heap = Self { data };
        if heap.data.len() > 1 {
            for i in (0..heap.data.len() / 2).rev() {
                heap.sift_down(i);
            }
        }
        heap
    }

    fn push(&mut self, val: i32) {
        self.data.push(val);
        self.sift_up(self.data.len() - 1);
    }

    fn pop(&mut self) -> Option<i32> {
        if self.data.is_empty() {
            return None;
        }
        let root = self.data.swap_remove(0);
        if !self.data.is_empty() {
            self.sift_down(0);
        }
        Some(root)
    }

    fn sift_up(&mut self, mut i: usize) {
        while i > 0 {
            let parent = (i - 1) / 2;
            if self.data[i] >= self.data[parent] {
                break;
            }
            self.data.swap(i, parent);
            i = parent;
        }
    }

    fn sift_down(&mut self, mut i: usize) {
        let n = self.data.len();
        loop {
            let left = 2 * i + 1;
            let right = 2 * i + 2;
            let mut smallest = i;
            if left < n && self.data[left] < self.data[smallest] {
                smallest = left;
            }
            if right < n && self.data[right] < self.data[smallest] {
                smallest = right;
            }
            if smallest == i {
                break;
            }
            self.data.swap(i, smallest);
            i = smallest;
        }
    }
}

fn main() {
    assert_eq!(size_of::<PtrTreeNode>(), 24);
    assert_eq!(size_of::<i32>(), 4);

    let mut heap = MinHeap::from_vec(vec![14, 10, 9, 8, 7, 5, 3]);
    assert_eq!(heap.data.len(), 7);

    // Siblings left(0)=1 and right(0)=2 sit 4 bytes apart inside the same L1 cache line
    let stride = (&heap.data[2] as *const i32 as usize) - (&heap.data[1] as *const i32 as usize);
    assert_eq!(stride, size_of::<i32>());

    heap.push(1);
    let mut popped = Vec::with_capacity(8);
    while let Some(v) = heap.pop() {
        popped.push(v);
    }
    assert_eq!(popped, vec![1, 3, 5, 7, 8, 9, 10, 14]);

    println!(
        "Rust heap slot={}B vs PtrTreeNode={}B (6x smaller), sibling_stride={}B",
        size_of::<i32>(),
        size_of::<PtrTreeNode>(),
        stride
    );
}
```

---

## Where This Shows Up in Real Systems

- **Shortest-path & routing engines (Dijkstra / A\*)**: Priority queues extract the minimum-cost frontier vertex millions of times; flat binary or **4-ary heaps** dominate because zero-pointer sifting stays hot in L1/L2 cache.
- **Async runtimes & OS schedulers**: Timer queues and deadline schedulers track the next expiring task in \\( O(1) \\) `peek` / \\( O(\log N) \\) `pop` without per-timer node allocations.
- **External \\( k \\)-way merge sort (databases & LSM-trees like RocksDB)**: Merging \\( k \\) sorted SSTable iterators keeps a tiny contiguous min-heap of size \\( k \\) entirely resident in L1 cache.
