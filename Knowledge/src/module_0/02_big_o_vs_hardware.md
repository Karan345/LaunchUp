# 0.2 Big O vs. Hardware Reality

> **Core Concept**: Two algorithms with the exact same \\( O(N) \\) asymptotic complexity can differ in real runtime by **10×–30×** because Big O hides the memory hierarchy: 64-byte cache lines, L1/L2/L3 latency, and hardware prefetching.

---

## The Latency Wall

A modern CPU executes instructions in fractions of a nanosecond, while fetching a cold cache line from main DRAM stalls the core for **hundreds of clock cycles**:

| Storage Tier | Typical Size (per core / socket) | Typical Latency | Relative Scale |
| :--- | :--- | :--- | :--- |
| **CPU Registers** | ~1 KB | ~0.3 ns (1 cycle) | 1× |
| **L1 Data Cache** | 32–64 KB | ~1 ns (4 cycles) | ~3× |
| **L2 Cache** | 256 KB–1 MB | ~4 ns (12–14 cycles) | ~13× |
| **L3 Cache (Shared)** | 8–64 MB | ~15–20 ns (40–50 cycles) | ~50× |
| **Main RAM (DRAM)** | 16–128 GB | ~60–100 ns (200+ cycles) | ~250× |

Big O treats every memory read as \\( O(1) \\), blurring a 4-cycle L1 hit and a 250-cycle DRAM stall into the same constant.

---

## Cache Lines, Spatial Locality & Temporal Locality

When your code reads a single 4-byte `int32_t` / `i32`, the memory controller never transfers just 4 bytes—it fetches the entire aligned **64-byte cache line** containing that address (16 consecutive `i32` values):

- **Spatial locality**: Accessing nearby addresses (`a[i]`, `a[i+1]`, `a[i+2]`) reuses the other 15 elements already sitting in the fetched cache line and lets the **hardware prefetcher** stream upcoming lines before your loop even asks for them.
- **Temporal locality**: Reusing the same hot addresses repeatedly keeps them resident in L1/L2 cache instead of evicting them back to L3/DRAM.

For \\( N \\) elements of size \\( s \\) bytes and cache-line width \\( B = 64 \\) bytes:

\\[
\text{Cache Lines (Sequential, stride } 1\text{)} = \left\lceil \frac{N \cdot s}{B} \right\rceil
\\]

\\[
\text{Cache Lines (Strided, } k \cdot s \ge B\text{)} \approx N \implies \text{Amplification} = \frac{B}{s}
\\]

For 4-byte integers (\\( s = 4 \\)), jumping across cache lines touches up to \\( 64 / 4 = 16\times \\) more cache lines for the **exact same number of additions**!

---

## C++20 vs. Rust Memory Comparison: Row-Major vs. Column-Major

Both C++ `std::vector<int32_t>` and Rust `Vec<i32>` store a flattened `ROWS × COLS` matrix in **row-major order**: `(r, c)` lives at index `r * COLS + c`.

- **Row-major traversal** steps by `+4` bytes (`sizeof(int32_t)`) → **16 elements per 64-byte cache line**.
- **Column-major traversal** steps by `+COLS * 4` bytes (`2048` bytes for `COLS = 512`) → **every single read jumps 32 cache lines ahead**, wasting 60 of every 64 bytes fetched.

![64-Byte Cache Line Spatial Locality: Row-Major vs. Column-Major](../assets/cache_line_locality.svg)

### C++20 (Stride & Locality Verification)

```cpp
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    constexpr std::size_t ROWS = 512;
    constexpr std::size_t COLS = 512;
    std::vector<int32_t> grid(ROWS * COLS, 1);

    // Verify exact physical byte strides in row-major memory
    const auto row_stride = reinterpret_cast<std::uintptr_t>(&grid[1]) -
                            reinterpret_cast<std::uintptr_t>(&grid[0]);
    const auto col_stride = reinterpret_cast<std::uintptr_t>(&grid[COLS]) -
                            reinterpret_cast<std::uintptr_t>(&grid[0]);
    assert(row_stride == 4);
    assert(col_stride == COLS * 4);

    // 1. Row-major scan: stride = 4B (16 elements per 64B cache line)
    auto t0 = std::chrono::steady_clock::now();
    int64_t row_sum = 0;
    for (std::size_t r = 0; r < ROWS; ++r) {
        const std::size_t base = r * COLS;
        for (std::size_t c = 0; c < COLS; ++c) {
            row_sum += grid[base + c];
        }
    }
    auto t1 = std::chrono::steady_clock::now();

    // 2. Column-major scan: stride = 2048B (new 64B cache line every step)
    int64_t col_sum = 0;
    for (std::size_t c = 0; c < COLS; ++c) {
        for (std::size_t r = 0; r < ROWS; ++r) {
            col_sum += grid[r * COLS + c];
        }
    }
    auto t2 = std::chrono::steady_clock::now();

    assert(row_sum == col_sum);
    assert(row_sum == static_cast<int64_t>(ROWS * COLS));

    const auto row_us = std::chrono::duration_cast<std::chrono::microseconds>(t1 - t0).count();
    const auto col_us = std::chrono::duration_cast<std::chrono::microseconds>(t2 - t1).count();
    std::cout << "C++ row_stride=" << row_stride << "B (" << row_us << "us), "
              << "col_stride=" << col_stride << "B (" << col_us << "us)\n";
    return 0;
}
```

### Rust (Stride & Locality Verification)

```rust
use std::time::Instant;

fn main() {
    const ROWS: usize = 512;
    const COLS: usize = 512;
    let grid: Vec<i32> = vec![1; ROWS * COLS];

    // Verify exact physical byte strides in row-major memory
    let base_addr = grid.as_ptr() as usize;
    let row_stride = (&grid[1] as *const i32 as usize) - base_addr;
    let col_stride = (&grid[COLS] as *const i32 as usize) - base_addr;
    assert_eq!(row_stride, 4);
    assert_eq!(col_stride, COLS * 4);

    // 1. Row-major scan: slices iterate contiguously at 4-byte stride
    let t0 = Instant::now();
    let mut row_sum: i64 = 0;
    for row in grid.chunks_exact(COLS) {
        for &val in row {
            row_sum += val as i64;
        }
    }
    let row_us = t0.elapsed().as_micros();

    // 2. Column-major scan: striding by COLS jumps across 32 cache lines per read
    let t1 = Instant::now();
    let mut col_sum: i64 = 0;
    for c in 0..COLS {
        for r in 0..ROWS {
            col_sum += grid[r * COLS + c] as i64;
        }
    }
    let col_us = t1.elapsed().as_micros();

    assert_eq!(row_sum, col_sum);
    assert_eq!(row_sum, (ROWS * COLS) as i64);

    println!(
        "Rust row_stride={}B ({}us), col_stride={}B ({}us)",
        row_stride, row_us, col_stride, col_us
    );
}
```

---

## Key Takeaway

Notice how Rust's `grid.chunks_exact(COLS)` makes sequential, bounds-check-elided iteration natural while guaranteeing identical contiguous memory access to C++'s `grid[r * COLS + c]`. Big O tells you how work scales as \\( N \to \infty \\); **cache-line stride** tells you whether your CPU is computing or waiting on DRAM.
