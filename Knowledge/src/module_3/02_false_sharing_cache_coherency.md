# 3.2 False Sharing, Alignment & Cache Coherency

> **v0.2 Module 3** — *Scheduled Next*

## Planned Focus
- MESI/MOESI cache-coherency invalidation storms when two CPU cores mutate unrelated variables on the **same 64-byte cache line**.
- Comparing unpadded vs. `alignas(64)` (C++20) and `#[repr(align(64))]` (Rust) atomic counters and SPSC ring-buffer head/tail pointers.
