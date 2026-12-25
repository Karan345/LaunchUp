# 3.3 Branch Prediction, SIMD Lanes & SoA Layout

> **v0.2 Module 3** — *Scheduled*

## Planned Focus
- Why mispredicted branches flush 15–20 pipeline stages—and how branchless arithmetic (`cmov`) and Structure-of-Arrays (SoA) layouts unlock 256-bit/512-bit SIMD vectorization.
- Comparing AoS vs. SoA layouts and branchy vs. branchless kernels in C++20 and Rust.
