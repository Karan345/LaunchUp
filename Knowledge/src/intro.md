# DSA Knowledge Hub: Abstract Logic & Memory

A hardware-first, dual-language (**C++20 / Rust**) Data Structures & Algorithms knowledge hub focused on how abstract structures actually live in physical memory—stack frames, heap allocations, cache lines, and pointer chasing.

## Operating Rule

Every chapter pairs **one core conceptual model** with **one side-by-side C++ / Rust memory-layout comparison**, compiled and verified in CI (`g++ -std=c++20 -O2` and `rustc -O`).

## 15-Day Sprint Roadmap

| Phase | Days | Focus | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1: Ship the Live Site** | Days 1–2 | GitHub Pages CI/CD, chapter skeleton, Navy theme & MathJax lock | Published |
| **Phase 2: Module 0 — Foundations** | Days 3–6 | Hardware-first philosophy, Big O vs. cache latency, stack/heap layout & SVG diagrams | Published |
| **Phase 3: Module 1 — Linear & Contiguous Memory** | Days 7–11 | Arrays & `Vec`/`std::vector`, linked lists, ring buffers, hash tables & full verification | Published |
| **Phase 4: Module 2 — Trees, Heaps & Cache Locality** | Days 12–15 | Implicit binary heaps, flat-array DSU, Fenwick & segment trees, `v0.1` release | Next Up |

## Quick Verification

Visit [Theme, Code & MathJax Verification](./theme_verification.md) to verify Navy theme syntax highlighting, dual-language C++/Rust memory-layout snippets, and MathJax equation rendering.
