# 2.3 Fenwick Trees (BIT) & Segment Trees

> **Core Concept**: Range updates and prefix/interval queries (`sum`, `min`, `max`) look like recursive binary trees on paper, yet both **Fenwick Trees** (`N + 1` slots via `i & -i`) and **Iterative Bottom-Up Segment Trees** (`2N` slots via `i >> 1`) live inside **one flat contiguous array** with zero pointers and zero call-stack recursion.

---

## Fenwick Tree (Binary Indexed Tree): Bitwise Index Traversal

A naive prefix-sum array answers `sum(l..r)` in \\( O(1) \\) but pays \\( O(N) \\) on every point update. A **Fenwick Tree (BIT)** balances both to \\( O(\log N) \\) using **1-indexed** contiguous storage `bit[1..=N]` (only `N + 1` elements total!).

Each slot `bit[i]` stores the sum of the trailing power-of-two range ending at `i` whose length equals `i`'s **lowest set bit** (`lsb`):

\\[
\text{lsb}(i) = i \mathbin{\\&} (-i), \qquad \text{bit}[i] = \sum_{k = i - \text{lsb}(i) + 1}^{i} a[k]
\\]

- **Point update (`add(i, delta)`)** climbs to every covering range by adding the lowest set bit: `i += i & -i` (at most \\( \lfloor \log_2 N \rfloor + 1 \\) array writes).
- **Prefix query (`prefix(i)`)** peels off the lowest set bit: `i -= i & -i` (at most \\( \text{popcount}(i) \le \log_2 N \\) array reads!).
- **Range sum (`range_sum(l, r)`)**: \\( \text{prefix}(r) - \text{prefix}(l - 1) \\).

![Zero-Pointer Range Queries: Fenwick Tree vs. Iterative Segment Tree](../assets/fenwick_segment_layout.svg)

---

## Iterative Bottom-Up Segment Tree: Exact `2N` Flat Layout

Fenwick trees require an **invertible** operation (like `+` or `^`) so `prefix(r) - prefix(l - 1)` cancels out `[1..l-1]`. When you need a **non-invertible monoid** such as `min`, `max`, or `gcd`, reach for a **Segment Tree**.

Textbook recursive segment trees allocate `4N` slots and descend recursively (burning stack frames and branch-prediction entries). An **iterative bottom-up segment tree** stores all \\( N \\) leaves contiguously at `tree[N .. 2N]` and internal aggregates at `tree[1 .. N]`:

- **Exact `2N` memory** (half of a `4N` recursive tree, zero wasted padding levels).
- **Zero recursion**:
  - `update(pos, val)` sets `tree[pos + N] = val` and walks straight up via `p >>= 1`, combining `tree[p << 1]` and `tree[(p << 1) | 1]` (physically adjacent siblings!).
  - `query(l, r)` over half-open `[l, r)` starts at `l += N, r += N`, folds odd boundary endpoints (`if (l & 1) res = min(res, tree[l++])`, `if (r & 1) res = min(res, tree[--r])`), and shifts both up with `l >>= 1; r >>= 1`.

| Structure | Array Size | Supported Ops | Cache & Hardware Profile |
| :--- | :--- | :--- | :--- |
| **Fenwick Tree (BIT)** | `N + 1` | Invertible (`+`, `^`) | Tiny footprint (`8(N+1)`B for `i64`); tight 3-instruction bitwise loop |
| **Iterative Segment Tree** | `2N` | Any associative monoid (`min`, `max`, `gcd`, `+`) | Half the RAM of `4N` recursive trees; zero recursion; adjacent sibling reads |
| **Recursive Segment Tree** | `4N` | Monoids + lazy range updates | Required mainly when you need lazy propagation on arbitrary ranges |

---

## C++20 vs. Rust Memory Comparison

> **Predict Before You Read**: In two's complement arithmetic, why does `i & -i` isolate the lowest set `1`-bit—and why does Rust use `i & i.wrapping_neg()` on `usize` instead of `-i`?

Negating `i` in two's complement flips all bits and adds `1` (`~i + 1`): every trailing `0` flips to `1` and ripples the carry up to the **lowest `1`-bit**, which flips back to `1` while all higher bits stay inverted—so `i & (~i + 1)` masks out everything except that single lowest `1`-bit! Because Rust forbids unary `-` on unsigned `usize`, `i.wrapping_neg()` compiles to the **exact same single `NEG` + `AND` (or `BLSI` on x86-64 BMI1)** instruction sequence as C++'s `i & -i`!

### C++20 (`FenwickTree` `N + 1` + `IterativeSegTree` `2N` Range Min)

```cpp
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <vector>

class FenwickTree {
    std::vector<int64_t> bit_;  // 1-indexed: N + 1 contiguous i64 slots

public:
    explicit FenwickTree(std::size_t n) : bit_(n + 1, 0) {}

    // 0-indexed external API, 1-indexed internal bitwise climb
    void add(std::size_t idx0, int64_t delta) {
        for (std::size_t i = idx0 + 1; i < bit_.size(); i += i & (~i + 1)) {
            bit_[i] += delta;
        }
    }

    int64_t prefix_sum(std::size_t count) const {
        int64_t sum = 0;
        for (std::size_t i = count; i > 0; i -= i & (~i + 1)) {
            sum += bit_[i];
        }
        return sum;
    }

    // Half-open [l, r) sum
    int64_t range_sum(std::size_t l, std::size_t r) const {
        return prefix_sum(r) - prefix_sum(l);
    }

    std::size_t slot_count() const { return bit_.size(); }
};

class IterativeSegTree {
    std::size_t n_;
    std::vector<int32_t> tree_;  // Exact 2N flat slots: [1..N) internal, [N..2N) leaves

public:
    explicit IterativeSegTree(const std::vector<int32_t>& init)
        : n_(init.size()), tree_(2 * init.size(), std::numeric_limits<int32_t>::max()) {
        std::copy(init.begin(), init.end(), tree_.begin() + static_cast<std::ptrdiff_t>(n_));
        for (std::size_t i = n_; --i > 0;) {
            tree_[i] = std::min(tree_[i << 1], tree_[(i << 1) | 1]);
        }
    }

    void set(std::size_t pos, int32_t val) {
        std::size_t p = pos + n_;
        tree_[p] = val;
        for (p >>= 1; p > 0; p >>= 1) {
            tree_[p] = std::min(tree_[p << 1], tree_[(p << 1) | 1]);
        }
    }

    // Half-open [l, r) range minimum — zero recursion!
    int32_t range_min(std::size_t l, std::size_t r) const {
        int32_t res = std::numeric_limits<int32_t>::max();
        for (l += n_, r += n_; l < r; l >>= 1, r >>= 1) {
            if (l & 1) res = std::min(res, tree_[l++]);
            if (r & 1) res = std::min(res, tree_[--r]);
        }
        return res;
    }

    std::size_t slot_count() const { return tree_.size(); }
};

int main() {
    std::vector<int32_t> vals{7, 2, 9, 4, 1, 8, 3, 6};
    const std::size_t n = vals.size();

    FenwickTree ft(n);
    for (std::size_t i = 0; i < n; ++i) ft.add(i, vals[i]);
    IterativeSegTree st(vals);

    assert(ft.slot_count() == n + 1);
    assert(st.slot_count() == 2 * n);

    // Point updates at index 4 (+10 -> 11) and index 2 (-> 0)
    vals[4] += 10;
    ft.add(4, 10);
    st.set(4, vals[4]);

    vals[2] = 0;
    ft.add(2, -9);
    st.set(2, 0);

    // Exhaustively verify every [l, r) range against brute-force truth
    for (std::size_t l = 0; l < n; ++l) {
        int64_t expected_sum = 0;
        int32_t expected_min = std::numeric_limits<int32_t>::max();
        for (std::size_t r = l + 1; r <= n; ++r) {
            expected_sum += vals[r - 1];
            expected_min = std::min(expected_min, vals[r - 1]);
            assert(ft.range_sum(l, r) == expected_sum);
            assert(st.range_min(l, r) == expected_min);
        }
    }

    std::cout << "C++ Fenwick=" << ft.slot_count() << " slots (" << ft.slot_count() * sizeof(int64_t)
              << "B), IterSegTree=" << st.slot_count() << " slots ("
              << st.slot_count() * sizeof(int32_t) << "B)\n";
    return 0;
}
```

### Rust (`FenwickTree` `N + 1` with `wrapping_neg()` + `IterativeSegTree` `2N`)

```rust
use std::mem::size_of;

struct FenwickTree {
    bit: Vec<i64>, // 1-indexed: N + 1 contiguous i64 slots
}

impl FenwickTree {
    fn new(n: usize) -> Self {
        Self { bit: vec![0; n + 1] }
    }

    // 0-indexed external API, 1-indexed internal bitwise climb via wrapping_neg()
    fn add(&mut self, idx0: usize, delta: i64) {
        let mut i = idx0 + 1;
        while i < self.bit.len() {
            self.bit[i] += delta;
            i += i & i.wrapping_neg();
        }
    }

    fn prefix_sum(&self, mut count: usize) -> i64 {
        let mut sum = 0;
        while count > 0 {
            sum += self.bit[count];
            count -= count & count.wrapping_neg();
        }
        sum
    }

    // Half-open [l, r) sum
    fn range_sum(&self, l: usize, r: usize) -> i64 {
        self.prefix_sum(r) - self.prefix_sum(l)
    }
}

struct IterativeSegTree {
    n: usize,
    tree: Vec<i32>, // Exact 2N flat slots: [1..N) internal, [N..2N) leaves
}

impl IterativeSegTree {
    fn from_slice(init: &[i32]) -> Self {
        let n = init.len();
        let mut tree = vec![i32::MAX; 2 * n];
        tree[n..2 * n].copy_from_slice(init);
        for i in (1..n).rev() {
            tree[i] = tree[i << 1].min(tree[(i << 1) | 1]);
        }
        Self { n, tree }
    }

    fn set(&mut self, pos: usize, val: i32) {
        let mut p = pos + self.n;
        self.tree[p] = val;
        p >>= 1;
        while p > 0 {
            self.tree[p] = self.tree[p << 1].min(self.tree[(p << 1) | 1]);
            p >>= 1;
        }
    }

    // Half-open [l, r) range minimum — zero recursion!
    fn range_min(&self, mut l: usize, mut r: usize) -> i32 {
        let mut res = i32::MAX;
        l += self.n;
        r += self.n;
        while l < r {
            if l & 1 == 1 {
                res = res.min(self.tree[l]);
                l += 1;
            }
            if r & 1 == 1 {
                r -= 1;
                res = res.min(self.tree[r]);
            }
            l >>= 1;
            r >>= 1;
        }
        res
    }
}

fn main() {
    let mut vals = vec![7i32, 2, 9, 4, 1, 8, 3, 6];
    let n = vals.len();

    let mut ft = FenwickTree::new(n);
    for (i, &v) in vals.iter().enumerate() {
        ft.add(i, v as i64);
    }
    let mut st = IterativeSegTree::from_slice(&vals);

    assert_eq!(ft.bit.len(), n + 1);
    assert_eq!(st.tree.len(), 2 * n);

    // Point updates at index 4 (+10 -> 11) and index 2 (-> 0)
    vals[4] += 10;
    ft.add(4, 10);
    st.set(4, vals[4]);

    vals[2] = 0;
    ft.add(2, -9);
    st.set(2, 0);

    // Exhaustively verify every [l, r) range against brute-force truth
    for l in 0..n {
        let mut expected_sum = 0i64;
        let mut expected_min = i32::MAX;
        for r in (l + 1)..=n {
            expected_sum += vals[r - 1] as i64;
            expected_min = expected_min.min(vals[r - 1]);
            assert_eq!(ft.range_sum(l, r), expected_sum);
            assert_eq!(st.range_min(l, r), expected_min);
        }
    }

    println!(
        "Rust Fenwick={} slots ({}B), IterSegTree={} slots ({}B)",
        ft.bit.len(),
        ft.bit.len() * size_of::<i64>(),
        st.tree.len(),
        st.tree.len() * size_of::<i32>()
    );
}
```

---

## Where This Shows Up in Real Systems

- **Order books & financial matching engines**: Fenwick trees maintain cumulative liquidity/volume across thousands of price ticks so market-impact queries run in \\( O(\log N) \\) with an entire tree fitting inside L2 cache.
- **Data compression (arithmetic coding)**: Adaptive symbol-frequency tables use Fenwick trees to update symbol weights and binary-search cumulative frequencies in \\( O(\log \Sigma) \\).
- **Time-series & telemetry databases**: Iterative `2N` segment trees accelerate rolling `min`/`max`/`sum` window aggregations over fixed-size ring windows without heap-allocating tree nodes.
