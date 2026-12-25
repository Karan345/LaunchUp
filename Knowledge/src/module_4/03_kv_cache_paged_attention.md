# 4.3 KV Cache, Ring Buffers & PagedAttention

> **v0.2 Module 4** — *Scheduled*

## Planned Focus
- Why autoregressive LLM decoding is memory-bandwidth bound on the KV cache, how sliding-window attention maps directly to Ch 1.3's ring buffer, and how **PagedAttention** solves heap fragmentation using OS-style block tables.
- Implementing a paged KV-block allocator in C++20 and Rust with fixed-size contiguous pages.
