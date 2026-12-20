---
name: dsa-sprint-workflow
description: 15-day sprint specification, dual-language C++/Rust memory-layout standards, and build/deploy workflow for the DSA Knowledge Hub mdBook hosted in Karan345/LaunchUp.
---
# DSA Knowledge Hub — 15-Day Sprint Workflow

This repository (`Karan345/LaunchUp`) hosts the **DSA Knowledge Hub: Abstract Logic & Memory** mdBook under `Knowledge/`, deployed via GitHub Pages (`.github/workflows/deploy.yml`).

- **Source specification (Google Drive)**: `DSA_Website / DSA Knowledge Hub — 15-Day Sprint Plan.pdf` (Drive ID: `1jNmc3Oc3GBo-6ju5h2DW76tTlD8JbKlk`)
- **Book root**: `Knowledge/` (`Knowledge/book.toml`, `Knowledge/src/SUMMARY.md`, chapters under `Knowledge/src/`)
- **Toolchain & Theme**: `mdBook v0.5.4`, Navy theme, MathJax enabled, search enabled.
- **Operating Rule**: One small commit per day: **1 core concept + 1 C++/Rust memory comparison**, prioritizing C++ and Rust memory-layout fidelity over high-level abstractions.
- **Local Windows constraint**: Never regenerate or alter the user's local `.\mdbook.exe` setup on Windows; `mdbook.exe` is gitignored.

## 15-Day Sprint Plan

### Phase 1: Ship the Live Site (Days 1–2)
- **Day 1 — Repo & Live CI/CD**: `.github/workflows/deploy.yml` building `Knowledge/` with mdBook v0.5.4 and deploying to GitHub Pages (repo Settings → Pages → Source: **GitHub Actions**).
- **Day 2 — Structure & Theme Lock**: Replace default `Knowledge/src/SUMMARY.md` with full chapter skeleton (Module 0: Foundations, Module 1: Linear & Contiguous Memory, Module 2: Trees/Heaps & Cache Locality). Add dual-language code block test (C++ / Rust) and MathJax equation test.

### Phase 2: Module 0 — Hardware-First Foundation (Days 3–6)
- **Day 3 — Ch 0.1: Introduction & Philosophy**: Why low-level memory awareness and hardware-first conceptual models beat rote memorization.
- **Day 4 — Ch 0.2: Big O vs. Hardware Reality**: Asymptotic bounds vs. cache lines, L1/L2/L3 latency, spatial vs. temporal locality.
- **Day 5 — Ch 0.3: Stack, Heap & Memory Layout**: C++ value/pointer semantics vs. Rust ownership/borrowing using the same memory layout diagram.
- **Day 6 — Review & Publish Module 0**: Review prose, add concise ASCII/SVG memory layout diagrams, verify build, push Module 0 live.

### Phase 3: Module 1 — Contiguous vs. Linked Memory (Days 7–11)
- **Day 7 — Arrays & `Vec` / `std::vector`**: Amortized growth, capacity vs. length, reallocation behavior, cache-friendly iteration.
- **Day 8 — Linked Lists**: Why pointer chasing kills hardware prefetchers, heap fragmentation costs, rare valid use cases.
- **Day 9 — Stacks, Queues & Ring Buffers**: Fixed-capacity circular buffers in both C++ and Rust with wrap-around index arithmetic.
- **Day 10 — Hash Tables**: Open addressing vs. separate chaining, load factor thresholds, cache-line probing strategies.
- **Day 11 — Buffer & Verification Day**: Compile and verify every C++ and Rust snippet in Module 1, fix formatting/typos, push Module 1 live.

### Phase 4: Module 2 — First Non-Linear Structures & Polish (Days 12–15)
- **Day 12 — Binary Heaps & Priority Queues**: Implicit array indexing (`2i + 1`, `2i + 2`) and zero-pointer tree traversal in contiguous memory.
- **Day 13 — Disjoint Set Union (DSU)**: Flat array representation, path compression, union by rank/size in C++ and Rust.
- **Day 14 — Fenwick Trees (BIT) / Segment Trees**: Prefix/range queries connected directly to contiguous array layout and bitwise index traversal.
- **Day 15 — Sprint Retrospective & Release**: Check broken links, test search bar, verify mobile rendering, tag `v0.1` on GitHub.

## Verification & Build Commands

Run from repository root (`/home/antigravity/Karan345/LaunchUp`):

```bash
# Verify every runnable C++20 and Rust snippet under Knowledge/src/
python3 scripts/verify_snippets.py

# Build mdBook (when mdbook v0.5.4 is installed on PATH)
mdbook build Knowledge

# Local preview server
mdbook serve Knowledge --open
```

### Code Block Conventions
- Use ```` ```cpp ```` and ```` ```rust ```` with complete `int main()` / `fn main()` whenever possible so `scripts/verify_snippets.py` compiles and executes them automatically.
- Mark illustrative non-standalone fragments without `main()` naturally (the verifier skips fragments without `main`), or tag intentionally non-compiling examples with ```` ```cpp,ignore ```` / ```` ```rust,ignore ````.
