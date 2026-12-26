---
name: dsa-sprint-workflow
description: Specification, Co-Author Mode workflow, dual-language C++/Rust memory-layout standards, v0.2 Silicon-to-AI curriculum, and build/deploy workflow for SilicoAbstract (mdBook hosted in Karan345/SilicoAbstract).
---
# SilicoAbstract — Workflow & Roadmap (`v0.1` + `v0.2`)

This repository (`Karan345/SilicoAbstract`) hosts **SilicoAbstract** (Semiconductors → Systems DSA → AI Systems) under `Knowledge/`, deployed via GitHub Pages (`.github/workflows/deploy.yml`).

- **Source specifications**: `DSA_Website / DSA Knowledge Hub — 15-Day Sprint Plan.pdf` (Drive ID: `1jNmc3Oc3GBo-6ju5h2DW76tTlD8JbKlk`) and attached repo `Karan345/sandboxprof` (`CrystalGrowth.md`, `Traansformers.md`, `DSAStacks.md`, `Queues.md`).
- **Book root**: `Knowledge/` (`Knowledge/book.toml`, `Knowledge/src/SUMMARY.md`, chapters under `Knowledge/src/`, SVGs under `Knowledge/src/assets/`)
- **Toolchain & Theme**: `mdBook v0.5.4`, Navy theme, MathJax 2.7.1 enabled, boolean search enabled.
- **SEO guard**: `Knowledge/theme/head.hbs` keeps `<meta name="robots" content="noindex, nofollow">` active until ~March 27, 2027.
- **Authoring Mode — Co-Author Mode (Active)**: Never draft new chapters unilaterally. Start each chapter by inviting the user's rough notes, mental model, or code attempt first, refine together around their voice, generate/align the dark-Navy SVG diagram, and run a brief 2-question whiteboard check before opening the PR.
- **Operating Rule**: One focused commit per chapter: **1 core concept + 1 bespoke dark-Navy SVG diagram + 1 C++20/Rust memory or physics model**, verified with zero compiler warnings.
- **Local Windows constraint**: Never regenerate or alter the user's local `.\mdbook.exe` setup on Windows; `mdbook.exe` is gitignored.

## Completed `v0.1` (15-Day Sprint — Tagged `v0.1`)
- **Module 0: Foundations**: `0.1` Philosophy & Struct Padding, `0.2` Big O vs. Hardware Reality, `0.3` Stack, Heap & Memory Layout
- **Module 1: Linear & Contiguous Memory**: `1.1` Arrays & `Vec`/`std::vector`, `1.2` Linked Lists, `1.3` Stacks, Queues & Ring Buffers, `1.4` Hash Tables
- **Module 2: Trees, Heaps & Cache Locality**: `2.1` Binary Heaps & Priority Queues, `2.2` Disjoint Set Union (DSU), `2.3` Fenwick Trees (BIT) & Iterative Segment Trees
- **Retrospective**: `Knowledge/src/retrospective.md` (`v0.1` Byte-for-Byte Memory Cheat Sheet)

## Active `v0.2` Expansion (Silicon → Systems DSA → AI Systems)
- **Module 3: Semiconductor Fabrication & Silicon Reality**
  - `3.1` Crystal Growth & Silicon Wafers (EGS, CZ & FZ) (`module_3/00_crystal_growth.md`)
  - `3.2` Wafer Processing: Oxidation, Lithography, Etching & Doping (`module_3/02_wafer_processing.md`)
  - `3.3` SRAM, DRAM & HBM: The Silicon Energy Wall (`module_3/01_sram_dram_hbm.md`)
  - `3.4` False Sharing, Alignment & Cache Coherency (`module_3/02_false_sharing_cache_coherency.md`)
  - `3.5` Branch Prediction, SIMD Lanes & SoA Layout (`module_3/03_branchless_simd_soa.md`)
- **Module 4: AI Systems Memory & Data Structures**
  - `4.1` Contiguous Tensors, Strides & Zero-Copy Views (`module_4/01_tensors_strides.md`)
  - `4.2` Cache Tiling & FlashAttention Intuition (`module_4/02_tiling_flash_attention.md`)
  - `4.3` KV Cache, Ring Buffers & PagedAttention (`module_4/03_kv_cache_paged_attention.md`)
  - `4.4` Quantization (`INT8`/`INT4`) & Sparse CSR (`module_4/04_quantization_csr.md`)

## Verification & Build Commands

Run from repository root (`/home/antigravity/Karan345/SilicoAbstract`):

```bash
# Verify every runnable C++20 (-Werror) and Rust (-D warnings) snippet under Knowledge/src/
python3 scripts/verify_snippets.py

# Build mdBook (mdBook v0.5.4)
mdbook build Knowledge

# Local preview server
mdbook serve Knowledge --open
```

### Markdown / MathJax Rules (mdBook v0.5.4 + MathJax 2.7.1)
- Inline math: `\\( ... \\)`; Display math: `\\[ ... \\]`.
- Escape literal `&` inside math as `\\&` (e.g., `\mathbin{\\&}`), and escape underscores `\_` if two underscores appear on the same line so Markdown never emits `<em>` tags inside math.
- Verify all SVGs are valid XML with `viewBox` and `width="100%"` for mobile responsiveness.
