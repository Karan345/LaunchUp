# 4.1 Contiguous Tensors, Strides & Zero-Copy Views

> **v0.2 Module 4** — *Scheduled*

## Planned Focus
- How PyTorch, ggml, and Candle represent N-dimensional tensors as a flat 1D buffer + `(shape, strides, offset)` metadata—enabling \\( O(1) \\) zero-copy `transpose()`, `slice()`, and `broadcast()`.
- Building a strided 2D tensor view in C++20 (`std::span`/strides) and Rust (`&[f32]`/strides) and analyzing `NHWC` vs. `NCHW` cache locality.
