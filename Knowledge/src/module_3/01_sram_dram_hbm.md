# 3.1 SRAM, DRAM & HBM: The Silicon Energy Wall

> **Core Concept**: Every rule in Modules 0–2—contiguous arrays, struct packing, zero-pointer trees—and every breakthrough in modern AI inference—FlashAttention, KV-cache quantization, batching—exists for **one physical reason in silicon**: moving bits off-chip costs **100×–1,000× more energy and time** than doing arithmetic on them.

---

## Transistor Physics: Why Fast Memory Is Tiny and Big Memory Is Slow

At the circuit level, computer memory is not a smooth continuum—it is built from two fundamentally different semiconductor bitcells:

1. **On-Chip 6T SRAM (L1/L2 Cache & GPU Shared Memory)**:
   - Stores each bit in a **6-transistor** cross-coupled inverter latch (`6T`).
   - Reads are fast (~1 ns) and non-destructive, with no refresh required.
   - **Silicon constraint**: 6 transistors occupy massive die area and leak static power continuously—and SRAM bitcell area has scaled far more slowly than logic transistors at 5 nm / 3 nm nodes. That is why a modern CPU core still only gets **32–64 KB of L1 data cache**, and even a flagship AI GPU only gets **~256 KB of on-chip SRAM (shared memory) per SM**.
2. **Off-Chip 1T1C DRAM & HBM3E (Main Memory & GPU VRAM)**:
   - Stores each bit as electric charge on a tiny capacitor behind **1 access transistor** (`1T1C`)—orders of magnitude denser and cheaper per gigabyte.
   - **Silicon constraint**: Reading a capacitor discharges it (destructive read + periodic refresh). Cells are organized into 2D banks with a wide **row buffer** (typically 1–8 KB). Opening a new row (`ACTIVATE` / `PRECHARGE`) is slow; streaming consecutive columns from an already-open row (**row-buffer hit**) saturates peak burst bandwidth.
   - **HBM (High Bandwidth Memory)** stacks 8–12 DRAM dies vertically via Through-Silicon Vias (**TSVs**) on a silicon interposer right next to the GPU die, widening the bus from 64 bits (DDR) to **1,024+ bits per stack** (~3–8 TB/s total)—yet every byte still travels off-die over capacitive wires!

![The Silicon Energy Wall: 6T SRAM vs. 1T1C DRAM/HBM](../assets/silicon_memory_wall.svg)

In Mark Horowitz's classic semiconductor energy breakdown (and the same relative ratio holds on modern nodes), a 16-bit floating-point or 8-bit integer multiply-accumulate (**MAC**) burns **< 0.5 picojoules**, while fetching 64 bits from off-chip DRAM burns **hundreds of picojoules**—a **~1,000× energy wall**.

---

## The Roofline Model & Arithmetic Intensity (Where Silicon Meets AI)

How do you tell whether a kernel (a DSA scan, a database join, or an LLM forward pass) is limited by **compute silicon (ALU / Tensor Cores)** or by **memory wires (DRAM / HBM bandwidth)**?

Define **Arithmetic Intensity** (\\( \text{AI} \\)) as the ratio of useful math operations to bytes moved across the memory bus:

\\[
\text{AI} = \frac{\text{FLOPs}}{\text{Bytes Transferred}}, \qquad \text{Attainable Perf} = \min\!\big(\text{Peak FLOP/s},\; \text{Bandwidth} \times \text{AI}\big)
\\]

The hardware **ridge point** is \\( \text{AI}^* = \text{Peak FLOP/s} / \text{Bandwidth} \\). On a modern AI accelerator (~1,000 TFLOP/s FP16 peak, ~3.3 TB/s HBM3 bandwidth), \\( \text{AI}^* \approx 300 \text{ FLOPs/byte} \\):

- **LLM Token Decode (`batch = 1`, Matrix-Vector Multiply `GEMV`)**: Multiplying a \\( d \times d \\) weight matrix \\( W \\) (\\( 2d^2 \\) bytes in FP16) by a single token vector \\( x \\) performs \\( 2d^2 \\) FLOPs → \\( \text{AI} \approx 1 \text{ FLOP/byte} \\)! Because \\( 1 \ll 300 \\), **99% of the Tensor Cores sit idle waiting on HBM**!
- **LLM Prefill / Batched Decode (`batch = B`, Matrix-Matrix Multiply `GEMM`)**: Reusing the *exact same* weight matrix \\( W \\) loaded once into SRAM across \\( B \\) tokens multiplies useful work by \\( B \\) while barely increasing weight reads → \\( \text{AI} \approx B \text{ FLOPs/byte} \\), climbing straight up the Roofline slope toward peak silicon utilization!

---

## C++20 vs. Rust Memory Comparison: GEMV (`batch = 1`) vs. Batched GEMM (`batch = 32`)

> **Predict Before You Read**: Suppose a weight matrix `W` has shape `256 × 256` (`256 KB` of `f32` — too big for a 32 KB L1 cache). If you multiply `W` by `1` input vector (`batch = 1`) vs. `32` input vectors (`batch = 32`), how much does the **weight-matrix byte traffic per output token** drop—and why do both C++20 `std::span` and Rust `&[f32]` let us slice rows with zero heap copies?

Reusing each loaded row of `W` across `B = 32` batch vectors amortizes the `256 KB` weight transfer by **32×**, boosting arithmetic intensity from **~0.5 FLOP/byte** (`f32`) to **~14.2 FLOP/byte**—the exact hardware principle behind **continuous batching** in vLLM and **tile reuse** in BLAS/CUDA!

### C++20 (`std::span` Zero-Copy Row Views & Roofline Arithmetic Intensity)

```cpp
#include <cassert>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <span>
#include <vector>

struct KernelStats {
    double flops;
    double bytes_moved;
    double arithmetic_intensity() const { return flops / bytes_moved; }
};

// Memory-bound GEMV (batch = 1): streams entire M x K weight matrix once for 1 vector
KernelStats gemv_f32(std::span<const float> w, std::span<const float> x,
                     std::span<float> y, std::size_t m, std::size_t k) {
    for (std::size_t r = 0; r < m; ++r) {
        const auto row = w.subspan(r * k, k);  // Zero-copy 16-byte view (ptr + len)
        float acc = 0.0f;
        for (std::size_t c = 0; c < k; ++c) {
            acc += row[c] * x[c];
        }
        y[r] = acc;
    }
    const double flops = 2.0 * static_cast<double>(m * k);
    const double bytes = static_cast<double>((m * k + k + m) * sizeof(float));
    return {flops, bytes};
}

// Batched GEMM (batch = B): reuses every loaded weight element across B vectors!
KernelStats batched_gemm_f32(std::span<const float> w, std::span<const float> x_batch,
                             std::span<float> y_batch, std::size_t m, std::size_t k,
                             std::size_t b) {
    for (std::size_t r = 0; r < m; ++r) {
        const auto w_row = w.subspan(r * k, k);
        auto y_row = y_batch.subspan(r * b, b);
        for (std::size_t j = 0; j < b; ++j) y_row[j] = 0.0f;

        // Loop order (r, c, j) keeps w_row[c] in a register across all B outputs
        for (std::size_t c = 0; c < k; ++c) {
            const float w_val = w_row[c];
            const auto x_row = x_batch.subspan(c * b, b);
            for (std::size_t j = 0; j < b; ++j) {
                y_row[j] += w_val * x_row[j];
            }
        }
    }
    const double flops = 2.0 * static_cast<double>(m * k * b);
    const double bytes = static_cast<double>((m * k + k * b + m * b) * sizeof(float));
    return {flops, bytes};
}

int main() {
    static_assert(sizeof(std::span<const float>) == 16);  // Fat pointer: ptr + len
    constexpr std::size_t M = 256, K = 256, B = 32;

    std::vector<float> w(M * K, 0.5f);      // 256 KB (> 32 KB L1 SRAM)
    std::vector<float> x1(K, 1.0f);
    std::vector<float> y1(M, 0.0f);

    std::vector<float> xb(K * B, 1.0f);
    std::vector<float> yb(M * B, 0.0f);

    const auto s1 = gemv_f32(w, x1, y1, M, K);
    const auto sb = batched_gemm_f32(w, xb, yb, M, K, B);

    // Numerical equivalence: every batch column matches the single-vector output
    assert(std::fabs(y1[0] - 128.0f) < 1e-4f);
    assert(std::fabs(yb[0] - y1[0]) < 1e-4f);

    // Batching by 32 lifts arithmetic intensity from ~0.5 to ~12.8 FLOPs/byte (>25x!)
    assert(s1.arithmetic_intensity() < 0.55);
    assert(sb.arithmetic_intensity() > 12.0);

    std::cout << "C++ GEMV AI=" << s1.arithmetic_intensity()
              << " FLOP/B vs Batched(B=" << B << ") AI=" << sb.arithmetic_intensity()
              << " FLOP/B (weight_bytes=" << (w.size() * sizeof(float)) << "B)\n";
    return 0;
}
```

### Rust (`&[f32]` Zero-Copy Slice Views & Roofline Arithmetic Intensity)

```rust
use std::mem::size_of;

struct KernelStats {
    flops: f64,
    bytes_moved: f64,
}

impl KernelStats {
    fn arithmetic_intensity(&self) -> f64 {
        self.flops / self.bytes_moved
    }
}

// Memory-bound GEMV (batch = 1): streams entire M x K weight matrix once for 1 vector
fn gemv_f32(w: &[f32], x: &[f32], y: &mut [f32], m: usize, k: usize) -> KernelStats {
    for (r, y_out) in y.iter_mut().enumerate().take(m) {
        let row = &w[r * k..(r + 1) * k]; // Zero-copy 16-byte slice (&[f32])
        let mut acc = 0.0f32;
        for (&wv, &xv) in row.iter().zip(x.iter()) {
            acc += wv * xv;
        }
        *y_out = acc;
    }
    KernelStats {
        flops: 2.0 * (m * k) as f64,
        bytes_moved: ((m * k + k + m) * size_of::<f32>()) as f64,
    }
}

// Batched GEMM (batch = B): reuses every loaded weight element across B contiguous outputs
fn batched_gemm_f32(
    w: &[f32],
    x_batch: &[f32],
    y_batch: &mut [f32],
    m: usize,
    k: usize,
    b: usize,
) -> KernelStats {
    for r in 0..m {
        let w_row = &w[r * k..(r + 1) * k];
        let y_row = &mut y_batch[r * b..(r + 1) * b];
        y_row.fill(0.0);

        for (c, &w_val) in w_row.iter().enumerate() {
            let x_row = &x_batch[c * b..(c + 1) * b];
            for (y_cell, &x_val) in y_row.iter_mut().zip(x_row.iter()) {
                *y_cell += w_val * x_val;
            }
        }
    }
    KernelStats {
        flops: 2.0 * (m * k * b) as f64,
        bytes_moved: ((m * k + k * b + m * b) * size_of::<f32>()) as f64,
    }
}

fn main() {
    assert_eq!(size_of::<&[f32]>(), 16); // Identical 16-byte fat pointer to std::span!
    const M: usize = 256;
    const K: usize = 256;
    const B: usize = 32;

    let w = vec![0.5f32; M * K]; // 256 KB (> 32 KB L1 SRAM)
    let x1 = vec![1.0f32; K];
    let mut y1 = vec![0.0f32; M];

    let xb = vec![1.0f32; K * B];
    let mut yb = vec![0.0f32; M * B];

    let s1 = gemv_f32(&w, &x1, &mut y1, M, K);
    let sb = batched_gemm_f32(&w, &xb, &mut yb, M, K, B);

    assert!((y1[0] - 128.0).abs() < 1e-4);
    assert!((yb[0] - y1[0]).abs() < 1e-4);

    assert!(s1.arithmetic_intensity() < 0.55);
    assert!(sb.arithmetic_intensity() > 12.0);

    println!(
        "Rust GEMV AI={:.2} FLOP/B vs Batched(B={}) AI={:.2} FLOP/B (weight_bytes={}B)",
        s1.arithmetic_intensity(),
        B,
        sb.arithmetic_intensity(),
        w.len() * size_of::<f32>()
    );
}
```

---

## Where This Shows Up in Real Systems

- **Why Apple Silicon (M-series Ultra/Max) shines at local LLM inference**: Single-user LLM decoding (`batch = 1`) is almost purely **memory-bandwidth bound** (`AI ≈ 1`). Wide unified LPDDR5X buses (400–800 GB/s) let a laptop outpace much higher-TFLOP desktop chips bottlenecked on 80 GB/s DDR5!
- **Why `FP16 → INT4` quantization speeds up LLM token generation by ~3.5×**: Cutting weight size from 2 bytes to 0.5 bytes cuts off-chip DRAM/HBM traffic by **4×**—directly lifting the memory-bound Roofline ceiling (`Bandwidth × AI`).
- **Why NVIDIA H100/B200 and Google TPUs invest heavily in on-chip SRAM + HBM3E**: Every generation fights the exact same 1,000× silicon energy wall—keeping activations tiled in SRAM (FlashAttention, Ch 4.2) while widening off-chip HBM stacks for weights and KV caches (Ch 4.3).
