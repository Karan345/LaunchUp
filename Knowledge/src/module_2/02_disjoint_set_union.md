# 2.2 Disjoint Set Union (DSU)

> **Core Concept**: Disjoint Set Union (Union-Find) tracks dynamic connected components across an entire forest of trees using **one single flat `int32_t` / `i32` array**—zero pointers, zero separate `size[]` array, **4 bytes per element**, and amortized \\( O(\alpha(N)) \\) lookups that flatten trees to depth 1 in L1 cache.

---

## Single-Array Negative-Size Layout (4 Bytes per Element)

A textbook DSU allocates two parallel arrays: `parent[N]` and `size[N]` (or `rank[N]`). On 64-bit systems using `size_t` / `usize`, that costs **16 bytes per node** across two separate heap buffers—meaning every `unite()` touches two distinct cache regions.

Look at the mutual exclusion invariant of any DSU node `i`:
- If `i` is a **root**, it has no parent—it only needs to know its **component size**.
- If `i` is a **child**, it only needs to know its **parent index**—its own subtree size is never queried again.

By storing signed 32-bit integers (`int32_t` / `i32`), one single contiguous array `parent_or_size[N]` encodes **both**:
- `parent_or_size[i] < 0` → `i` is a **root**, and `-parent_or_size[i]` is its exact component size (initialized to `-1` for every node!).
- `parent_or_size[i] >= 0` → `parent_or_size[i]` is the index of `i`'s parent.

![Disjoint Set Union: Path Compression and Single-Array Negative-Size Layout](../assets/dsu_flat_array.svg)

This halves memory bandwidth vs. dual `int32_t` arrays (and cuts memory by **4×** vs. dual `usize` arrays): **16 nodes fit inside a single 64-byte cache line**, and checking whether a node is a root *and* reading its size takes **1 memory load instead of 2**.

---

## Union by Size + Path Compression = \\( O(\alpha(N)) \\)

Combining two simple rules prevents trees from ever degenerating into linked chains:

1. **Union by size**: Always attach the smaller root under the larger root (`size[big] += size[small]`). A node's depth can increase only when its component **at least doubles**, bounding maximum tree height by \\( \lfloor \log_2 N \rfloor \\) even without compression.
2. **Path compression**: During `find(x)`, once we reach the root `r`, re-point every visited node along the path directly to `r` (`parent_or_size[cur] = r`). Future lookups on those nodes hit the root in **1 hop**.

Together, \\( m \\) operations over \\( n \\) elements run in amortized time:

\\[
T(m, n) = O\big(m \cdot \alpha(n)\big), \qquad \alpha(n) \le 4 \text{ for all } n \le 2^{65536}
\\]

where \\( \alpha(n) \\) is the **inverse Ackermann function**—effectively a tiny constant for every dataset that can exist in physical memory.

*(Implementation detail: writing `find` iteratively—two-pass compression or one-pass path halving `data[x] = data[data[x]]`—eliminates call-stack recursion completely.)*

---

## C++20 vs. Rust Memory Comparison

> **Predict Before You Read**: A naive DSU stores `Vec<usize>` for `parent` plus `Vec<usize>` for `size` (**16 bytes/node** on 64-bit CPUs). Packing both into a single `Vec<i32>` / `std::vector<int32_t>` cuts memory by **4×** (`4 bytes/node`). What is the maximum number of elements a signed `int32_t` / `i32` DSU can safely index?

A signed 32-bit integer indexes up to \\( 2^{31} - 1 \approx 2.14 \times 10^9 \\) elements (~8.5 GB for the single array alone), covering virtually every in-memory graph while packing **16 elements per 64-byte cache line** instead of 4.

### C++20 (Single-Array Negative-Size `Dsu` with Iterative Path Compression)

```cpp
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <utility>
#include <vector>

class Dsu {
    // < 0: root storing (-component_size); >= 0: parent index
    std::vector<int32_t> data_;
    int32_t components_;

public:
    explicit Dsu(int32_t n) : data_(static_cast<std::size_t>(n), -1), components_(n) {}

    // Iterative two-pass path compression (zero recursion stack usage)
    int32_t find(int32_t x) {
        int32_t root = x;
        while (data_[static_cast<std::size_t>(root)] >= 0) {
            root = data_[static_cast<std::size_t>(root)];
        }
        while (x != root) {
            const int32_t next = data_[static_cast<std::size_t>(x)];
            data_[static_cast<std::size_t>(x)] = root;
            x = next;
        }
        return root;
    }

    bool unite(int32_t a, int32_t b) {
        int32_t ra = find(a);
        int32_t rb = find(b);
        if (ra == rb) return false;

        // Union by size: more negative value == larger component
        if (data_[static_cast<std::size_t>(ra)] > data_[static_cast<std::size_t>(rb)]) {
            std::swap(ra, rb);
        }
        data_[static_cast<std::size_t>(ra)] += data_[static_cast<std::size_t>(rb)];
        data_[static_cast<std::size_t>(rb)] = ra;
        --components_;
        return true;
    }

    int32_t component_size(int32_t x) {
        return -data_[static_cast<std::size_t>(find(x))];
    }

    int32_t raw_slot(int32_t x) const { return data_[static_cast<std::size_t>(x)]; }
    int32_t components() const { return components_; }
    const int32_t* raw_data() const { return data_.data(); }
};

int main() {
    // 4 bytes/node vs. 16 bytes/node for dual std::vector<std::size_t> arrays (4x smaller)
    static_assert(sizeof(int32_t) == 4);
    static_assert(2 * sizeof(std::size_t) == 16);

    Dsu dsu(6);
    assert(dsu.components() == 6);

    // Build two components: {0, 1, 3, 5} and {2, 4}
    assert(dsu.unite(0, 1));
    assert(dsu.unite(3, 5));
    assert(dsu.unite(1, 3));
    assert(dsu.unite(2, 4));
    assert(!dsu.unite(0, 5));  // Already connected

    assert(dsu.components() == 2);
    assert(dsu.component_size(5) == 4);
    assert(dsu.component_size(4) == 2);

    // After find(5), node 5 points directly to the root (depth 1!)
    const int32_t root0 = dsu.find(5);
    assert(dsu.raw_slot(5) == root0);
    assert(dsu.raw_slot(root0) == -4);

    const auto stride = reinterpret_cast<std::uintptr_t>(&dsu.raw_data()[1]) -
                        reinterpret_cast<std::uintptr_t>(&dsu.raw_data()[0]);
    assert(stride == 4);

    std::cout << "C++ DSU slot=" << sizeof(int32_t) << "B (4x smaller than dual size_t), "
              << "components=" << dsu.components() << ", stride=" << stride << "B\n";
    return 0;
}
```

### Rust (Single-Array Negative-Size `Dsu` with Iterative Path Compression)

```rust
use std::mem::{size_of, swap};

struct Dsu {
    // < 0: root storing (-component_size); >= 0: parent index
    data: Vec<i32>,
    components: i32,
}

impl Dsu {
    fn new(n: usize) -> Self {
        Self {
            data: vec![-1; n],
            components: n as i32,
        }
    }

    // Iterative two-pass path compression (zero recursion stack usage)
    fn find(&mut self, mut x: usize) -> usize {
        let mut root = x;
        while self.data[root] >= 0 {
            root = self.data[root] as usize;
        }
        while x != root {
            let next = self.data[x] as usize;
            self.data[x] = root as i32;
            x = next;
        }
        root
    }

    fn unite(&mut self, a: usize, b: usize) -> bool {
        let mut ra = self.find(a);
        let mut rb = self.find(b);
        if ra == rb {
            return false;
        }
        // Union by size: more negative value == larger component
        if self.data[ra] > self.data[rb] {
            swap(&mut ra, &mut rb);
        }
        self.data[ra] += self.data[rb];
        self.data[rb] = ra as i32;
        self.components -= 1;
        true
    }

    fn component_size(&mut self, x: usize) -> i32 {
        let root = self.find(x);
        -self.data[root]
    }
}

fn main() {
    // 4 bytes/node vs. 16 bytes/node for dual Vec<usize> arrays (4x smaller!)
    assert_eq!(size_of::<i32>(), 4);
    assert_eq!(2 * size_of::<usize>(), 16);

    let mut dsu = Dsu::new(6);
    assert_eq!(dsu.components, 6);

    // Build two components: {0, 1, 3, 5} and {2, 4}
    assert!(dsu.unite(0, 1));
    assert!(dsu.unite(3, 5));
    assert!(dsu.unite(1, 3));
    assert!(dsu.unite(2, 4));
    assert!(!dsu.unite(0, 5)); // Already connected

    assert_eq!(dsu.components, 2);
    assert_eq!(dsu.component_size(5), 4);
    assert_eq!(dsu.component_size(4), 2);

    // After find(5), node 5 points straight to the root (depth 1!)
    let root0 = dsu.find(5);
    assert_eq!(dsu.data[5], root0 as i32);
    assert_eq!(dsu.data[root0], -4);

    let stride = (&dsu.data[1] as *const i32 as usize) - (&dsu.data[0] as *const i32 as usize);
    assert_eq!(stride, 4);

    println!(
        "Rust DSU slot={}B (4x smaller than dual usize), components={}, stride={}B",
        size_of::<i32>(),
        dsu.components,
        stride
    );
}
```

---

## Where This Shows Up in Real Systems

- **Compiler type inference & unification**: Hindley-Milner type checkers—including **`rustc` itself** (via the `ena` union-find crate)—use flat union-find tables to unify millions of type variables during compilation.
- **Kruskal's Minimum Spanning Tree**: VLSI wire routing, network topology builders, and clustering pipelines sort edges once and use a single-array DSU to test cycle creation in near-constant time.
- **Computer vision & physics engines**: Connected-component labeling on 2D/3D pixel grids and collision-island solvers group touching bodies into independent simulation islands with zero heap churn.
