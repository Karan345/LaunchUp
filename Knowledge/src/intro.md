# DSA Knowledge Hub: Abstract Logic & Memory

A hardware-first, dual-language (**C++20 / Rust**) systems handbook connecting **Semiconductor Physics → Memory-Aware Data Structures → Modern AI Systems** around one guiding question:

> **How far can you push contiguous memory, 64-byte cache lines, and zero-pointer layouts before you ever pay for a pointer—and how does that same silicon memory wall dictate modern AI systems?**

Every single C++20 and Rust program in this book is **compiled and asserted automatically in CI** with zero warnings (`g++ -std=c++20 -O2 -Wall -Wextra -Werror` and `rustc -O -D warnings`) to verify exact byte sizes, alignment offsets, pointer strides, and invariants.

---

## Who This Handbook Is For
- **Engineers & CS students** moving beyond textbook Big-O into systems engineering, semiconductors/hardware-aware performance, databases, compilers, or AI inference infrastructure.
- **C++ developers learning Rust (and Rust developers learning C++)** who want to see where memory layouts are identical at the silicon level—and where language semantics (`repr(Rust)`, niche optimization, borrow-checked moves) diverge.

---

## How to Read Each Chapter
1. **Start with the SVG memory diagram** — inspect byte offsets, cache lines, and hardware tiers before reading code.
2. **Pause at *"Predict Before You Read"*** — test your hardware intuition before scrolling to the verification.
3. **Compare C++20 and Rust side by side** — copy, compile, and run either snippet locally; every assertion checks concrete memory behavior.
4. **Connect to production systems** — finish with *"Where This Shows Up in Real Systems"* (`io_uring`, Linux `list_head`, SwissTable/Abseil, RocksDB, `rustc`, HBM3E, FlashAttention, PagedAttention).

*Tip: Press **`S`** anywhere to search across all chapters, or use the top-right **Print** icon to export study notes as PDF.*

---

## Curriculum (`v0.1` + `v0.2` Silicon & AI Expansion)

| Module | Chapters | Hardware & Systems Theme |
| :--- | :--- | :--- |
| **Module 0: Foundations** *(v0.1)* | [0.1 Philosophy](./module_0/01_introduction_philosophy.md) · [0.2 Big O vs. Hardware](./module_0/02_big_o_vs_hardware.md) · [0.3 Stack & Heap](./module_0/03_stack_heap_memory.md) | Alignment, padding, L1/L2/L3 cache lines, ownership & moves |
| **Module 1: Linear & Contiguous Memory** *(v0.1)* | [1.1 Arrays & Vec](./module_1/01_arrays_vec.md) · [1.2 Linked Lists](./module_1/02_linked_lists.md) · [1.3 Ring Buffers](./module_1/03_stacks_queues_ring_buffers.md) · [1.4 Hash Tables](./module_1/04_hash_tables.md) | Contiguous buffers vs. pointer chasing, bitmask rings, flat open addressing |
| **Module 2: Trees, Heaps & Cache Locality** *(v0.1)* | [2.1 Binary Heaps](./module_2/01_binary_heaps.md) · [2.2 Disjoint Set Union](./module_2/02_disjoint_set_union.md) · [2.3 Fenwick & Segment Trees](./module_2/03_fenwick_segment_trees.md) | Zero-pointer implicit trees, single-array DSU, bitwise `i & -i` & `2N` range trees |
| **Module 3: Semiconductor Fab & Silicon Reality** *(v0.2)* | [3.1 Crystal Growth](./module_3/00_crystal_growth.md) · [3.2 Wafer Processing](./module_3/02_wafer_processing.md) · [3.3 SRAM, DRAM & HBM](./module_3/01_sram_dram_hbm.md) · [3.4 False Sharing](./module_3/02_false_sharing_cache_coherency.md) · [3.5 SIMD/SoA](./module_3/03_branchless_simd_soa.md) | Moore/Rock laws, EGS/CZ/FZ ingots, lithography, 6T SRAM vs. HBM, Roofline, coherency & SIMD |
| **Module 4: AI Systems Memory & Structures** *(v0.2)* | [4.1 Tensors & Strides](./module_4/01_tensors_strides.md) · [4.2 Tiling & FlashAttention](./module_4/02_tiling_flash_attention.md) · [4.3 KV Cache & PagedAttention](./module_4/03_kv_cache_paged_attention.md) · [4.4 Quantization & CSR](./module_4/04_quantization_csr.md) | Strided tensor views, SRAM tiling, ring/paged KV caches, `INT4` bit-packing & sparse graphs |

Ready for a one-page recap? Jump to the [v0.1 Memory Cheat Sheet & Retrospective](./retrospective.md).
