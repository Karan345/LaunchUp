# 4.4 Quantization (`INT8`/`INT4`) & Sparse CSR

> **v0.2 Module 4** — *Scheduled*

## Planned Focus
- Why packing two `INT4` weights per byte cuts HBM bandwidth by **4×** (same principle as Ch 0.1's struct packing!), plus Compressed Sparse Row (CSR) flat arrays for sparse graphs & MoE / pruned neural layers.
- Implementing symmetric `INT4` bit-packing + dequantized dot product and flat CSR SpMV in C++20 and Rust.
