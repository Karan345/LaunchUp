# DSA Knowledge Hub: Abstract Logic & Memory

A hardware-first, dual-language (**C++20 / Rust**) Data Structures & Algorithms handbook built around one guiding question:

> **How far can you push contiguous memory, 64-byte cache lines, and zero-pointer layouts before you ever pay for a pointer?**

Every single C++20 and Rust program in this book is **compiled and asserted automatically in CI** with zero warnings (`g++ -std=c++20 -O2 -Wall -Wextra -Werror` and `rustc -O -D warnings`) to verify exact byte sizes, alignment offsets, pointer strides, and invariants.

---

## Who This Handbook Is For
- **Engineers & CS students** who already know basic Big-O and want to level up into systems engineering, performance backend, databases, compilers, game engines, or low-latency infrastructure.
- **C++ developers learning Rust (and Rust developers learning C++)** who want to see where memory layouts are identical at the hardware level—and where language semantics (`repr(Rust)`, niche optimization, borrow-checked moves) diverge.

---

## How to Read Each Chapter
1. **Start with the SVG memory diagram** — inspect byte offsets, cache lines, and stack/heap layouts before reading code.
2. **Pause at *"Predict Before You Read"*** — test your hardware intuition before scrolling to the verification.
3. **Compare C++20 and Rust side by side** — copy, compile, and run either snippet locally; every assertion checks concrete memory behavior.
4. **Connect to production systems** — finish with *"Where This Shows Up in Real Systems"* (`io_uring`, Linux `list_head`, SwissTable/Abseil, RocksDB, `rustc`).

*Tip: Press **`S`** anywhere to search across all chapters, or use the top-right **Print** icon to export study notes as PDF.*

---

## v0.1 Curriculum

| Module | Chapters | Hardware Theme |
| :--- | :--- | :--- |
| **Module 0: Foundations** | [0.1 Philosophy](./module_0/01_introduction_philosophy.md) · [0.2 Big O vs. Hardware](./module_0/02_big_o_vs_hardware.md) · [0.3 Stack & Heap](./module_0/03_stack_heap_memory.md) | Alignment, padding, L1/L2/L3 cache lines, ownership & moves |
| **Module 1: Linear & Contiguous Memory** | [1.1 Arrays & Vec](./module_1/01_arrays_vec.md) · [1.2 Linked Lists](./module_1/02_linked_lists.md) · [1.3 Ring Buffers](./module_1/03_stacks_queues_ring_buffers.md) · [1.4 Hash Tables](./module_1/04_hash_tables.md) | Contiguous buffers vs. pointer chasing, bitmask rings, flat open addressing |
| **Module 2: Trees, Heaps & Cache Locality** | [2.1 Binary Heaps](./module_2/01_binary_heaps.md) · [2.2 Disjoint Set Union](./module_2/02_disjoint_set_union.md) · [2.3 Fenwick & Segment Trees](./module_2/03_fenwick_segment_trees.md) | Zero-pointer implicit trees, single-array DSU, bitwise `i & -i` & `2N` range trees |

Ready for a one-page recap? Jump to the [v0.1 Memory Cheat Sheet & Retrospective](./retrospective.md).
