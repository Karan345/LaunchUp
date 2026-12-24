# v0.1 Memory Cheat Sheet & Sprint Retrospective

Every data structure in **v0.1** distills down to physical bytes, cache-line density, and indirection cost.

---

## Byte-for-Byte Memory Cheat Sheet (64-Bit Systems, `i32` / `int32_t` Payloads)

| Chapter & Structure | Storage Layout | Bytes / Element | Elements / 64B Line | Key C++20 vs. Rust Takeaway |
| :--- | :--- | :--- | :--- | :--- |
| **0.1 Struct Record** (`tag`, `key`, `flags`) | Contiguous struct | `24B` (C++ naive) vs. `16B` (packed) | `2` vs. `4` | C++ keeps declaration order; Rust `repr(Rust)` auto-reorders (`#[repr(C)]` opts out) |
| **0.2 Matrix Scan** (`512×512`) | Row-major flat buffer | `4B` (`+4B` vs. `+2048B` stride) | `16` vs. `1` | Same \\( O(N) \\) Big O, up to \\( 16\times \\) cache-line traffic difference |
| **0.3 Single Heap Owner** | 8B stack ptr → heap | `8B` header + `8B` payload | — | C++ `std::move` writes runtime `nullptr`; Rust moves statically + `Option<Box<T>>` stays `8B` |
| **1.1 `std::vector` / `Vec`** | 24B header → flat heap | `4B` | `16` | `libstdc++` grows `0→1→2→4…`; Rust `Vec<i32>` skips tiny caps (`0→4→8…`) |
| **1.2 Singly Linked List** | Scattered heap nodes | `16B` node (`+8–16B` alloc) | `~1` (cold misses) | Identical `16B` node via niche opt; both need iterative destructor / `Drop` |
| **1.3 Ring Buffer** (`N = 8`) | Inline fixed array | `48B` total (entire queue!) | All `8` in 1 line | Power-of-two `(i + 1) & (N - 1)` turns ~20-cycle `DIV` into 1-cycle `AND` |
| **1.4 Flat Hash Map** | Contiguous `12B` slots | `12B` (`k`, `v`, `state`) | `5` | C++ `struct Slot` == Rust `enum Slot` (`12B`); tombstones preserve probe chains |
| **2.1 Binary Min-Heap** | Implicit flat array | `4B` (vs. `24B` ptr tree) | `16` (top 4 levels in 1 line!) | Zero pointers via `2i+1`, `2i+2`; Floyd `heapify` builds in \\( O(N) \\) |
| **2.2 Disjoint Set Union** | Single signed `i32` array | `4B` (4× smaller than dual `usize`) | `16` | Negative root = `-size`, non-negative = parent; \\( O(\alpha(N)) \\) amortized |
| **2.3 Fenwick / Iter. SegTree** | `N + 1` / `2N` flat arrays | `8B` (`i64` BIT) / `4B` (`i32` Seg) | `8` / `16` | Bitwise `i & -i` (`wrapping_neg()`) & bottom-up `i >> 1` eliminate recursion |

---

## v0.1 Release Retrospective (15-Day Sprint)

- **10 complete technical chapters** across Modules 0, 1, and 2, all following the **one core concept + one C++20/Rust memory comparison** rule.
- **10 bespoke dark-Navy SVG memory diagrams** illustrating exact byte offsets, cache lines, pointer chasing, and zero-pointer tree indexing.
- **20 CI-verified C++20 & Rust runnable programs** compiled with `-Wall -Wextra -Werror` and `-D warnings` on every push and pull request.
- **Automated GitHub Pages CI/CD** building with pinned `mdBook v0.5.4`, MathJax 2.7.1, and client-side boolean search.

### What's Next for v0.2
Potential follow-up modules to build on this foundation:
- **Module 3: Graphs in Contiguous Memory** — Compressed Sparse Row (CSR) adjacency arrays vs. `Vec<Vec<usize>>`, cache-friendly BFS/DFS, and Dijkstra with 4-ary heaps.
- **Module 4: Concurrency & Lock-Free Layouts** — False sharing (`alignas(64)` / `#[repr(align(64))]`), atomics & memory ordering, and SPSC lock-free ring buffers.
