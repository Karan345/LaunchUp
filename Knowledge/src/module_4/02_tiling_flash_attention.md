# 4.2 Cache Tiling & FlashAttention Intuition

> **v0.2 Module 4** — *Scheduled*

## Planned Focus
- Connecting CPU cache-blocked matrix multiplication directly to **FlashAttention**: tiling \\( Q, K, V \\) inside fast on-chip SRAM with online softmax so the \\( O(N^2) \\) attention matrix never touches slow HBM.
- Implementing tiled matrix multiplication & online streaming softmax in C++20 and Rust.
