# SilicoAbstract

[![Deploy SilicoAbstract to GitHub Pages](https://github.com/Karan345/SilicoAbstract/actions/workflows/deploy.yml/badge.svg)](https://github.com/Karan345/SilicoAbstract/actions/workflows/deploy.yml)
[![Release v0.1](https://img.shields.io/github/v/release/Karan345/SilicoAbstract?color=0284c7)](https://github.com/Karan345/SilicoAbstract/releases)

A hardware-first, dual-language (**C++20 / Rust**) systems handbook connecting **Semiconductor Fabrication → Memory-Aware Data Structures → Modern AI Systems**—built with `mdBook v0.5.4` and verified on every push with zero-warning CI compilation.

**Live Handbook**: https://karan345.github.io/SilicoAbstract/

![Struct Padding Layout Preview](Knowledge/src/assets/struct_padding_layout.svg)

---

## Core Thesis

> **How far can you push contiguous memory, 64-byte cache lines, and zero-pointer layouts before you ever pay for a pointer—and how does that same silicon memory wall shape modern AI systems?**

Every chapter pairs:
1. A bespoke **dark-Navy SVG memory diagram** showing exact byte offsets, cache lines, or hardware layouts.
2. A **Predict Before You Read** active-recall prompt.
3. Side-by-side **C++20** (`g++ -std=c++20 -O2 -Wall -Wextra -Werror`) and **Rust** (`rustc -O -D warnings`) programs verified automatically by [`scripts/verify_snippets.py`](scripts/verify_snippets.py).
4. **Where This Shows Up in Real Systems** callouts (`io_uring`, Linux `list_head`, SwissTable, RocksDB, `rustc`, FlashAttention, PagedAttention).

---

## Curriculum

| Module | Status | Chapters |
| :--- | :--- | :--- |
| **Module 0: Foundations** | `v0.1` Published | `0.1` Philosophy & Struct Padding · `0.2` Big O vs. Cache Latency · `0.3` Stack, Heap & Ownership |
| **Module 1: Linear & Contiguous Memory** | `v0.1` Published | `1.1` Arrays & `Vec`/`std::vector` · `1.2` Linked Lists · `1.3` Ring Buffers · `1.4` Flat Hash Tables |
| **Module 2: Trees, Heaps & Cache Locality** | `v0.1` Published | `2.1` Implicit Binary Heaps · `2.2` Single-Array DSU · `2.3` Fenwick (BIT) & Iterative Segment Trees |
| **Module 3: Semiconductor Fab & Silicon Reality** | `v0.2` In Progress | `3.1` Crystal Growth (EGS, CZ & FZ) · `3.2` Wafer Processing & Lithography · `3.3` SRAM, DRAM & HBM Energy Wall · `3.4` False Sharing · `3.5` SIMD/SoA |
| **Module 4: AI Systems Memory & Structures** | `v0.2` Planned | `4.1` Contiguous Tensors & Strides · `4.2` Cache Tiling & FlashAttention · `4.3` KV Cache & PagedAttention · `4.4` Quantization (`INT8`/`INT4`) & Sparse CSR |

---

## Build & Verify Locally

```bash
# Compile and run every C++20 and Rust program across all chapters (zero warnings enforced)
python3 scripts/verify_snippets.py

# Build static site (requires mdBook v0.5.4)
mdbook build Knowledge

# Local live-reload preview
mdbook serve Knowledge --open
```
