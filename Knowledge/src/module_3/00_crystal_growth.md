# 3.1 Crystal Growth & Silicon Wafers (EGS, CZ & FZ)

> **Core Concept**: Before a single transistor, L1 cache line, or AI tensor core can exist, sand (\\( \text{SiO}_2 \\)) must be refined to **99.9999999%+ Electronic-Grade Silicon (EGS)** and grown into a defect-free single-crystal ingot—under the twin economic forces of **Moore's Law** and **Rock's Law**.

---

## Moore's Law vs. Rock's Law: The Economics of Silicon Scaling

Two empirical laws govern the entire semiconductor industry:

1. **Moore's Law (Gordon Moore, 1965)**: The number of components (transistors) integrated onto a single IC doubles roughly every **2 years**.
2. **Rock's Law (Arthur Rock)**: The capital cost of building a leading-edge semiconductor fabrication plant (**fab**) doubles roughly every **4 years**.

\\[
N(t) = N\_0 \cdot 2^{(t - t\_0)/2}, \qquad \text{FabCost}(t) = C\_0 \cdot 2^{(t - t\_0)/4}
\\]

| Era | Typical Leading-Edge Node | Approximate Fab Cost (Rock's Law) |
| :--- | :--- | :--- |
| **1970s** | 10 µm – 3 µm | ~\$10M – \$50M |
| **1990s** | 350 nm – 180 nm | ~\$1B – \$2B |
| **2010s** | 14 nm – 7 nm | ~\$10B – \$12B |
| **2020s** | 3 nm – 2 nm (EUV / GAA) | **\$20B+** |

Notice the consequence: while transistor density explodes exponentially, **cost per fab explodes right alongside it**—which is why only a handful of leading-edge foundries (TSMC, Samsung, Intel) can fund sub-3 nm lines, and why every bit of silicon area (especially 6T SRAM in Ch 3.3!) is fiercely guarded.

---

## From Quartzite to Electronic-Grade Silicon (EGS)

Raw silicon never starts clean enough for electronics. Transforming beach sand / quartzite into wafer-ready silicon takes three purification stages:

1. **Metallurgical-Grade Silicon (MGS, ~98% pure)**: Quartzite (\\( \text{SiO}_2 \\)) is reduced with carbon in an electric-arc furnace (~1900 °C). Good enough for aluminum alloys, **10,000,000× too impure** for transistors.
2. **Electronic-Grade Silicon (EGS, 9N–11N purity = 99.9999999%+)**: MGS reacts with HCl to form liquid trichlorosilane (\\( \text{SiHCl}_3 \\)), which is repeatedly fractionally distilled and decomposed onto heated silicon rods (the **Siemens process**). Fewer than **1 impurity atom per billion silicon atoms** survives.
3. **Single-Crystal Ingot Growth**: EGS is still **polycrystalline** (full of grain boundaries that scatter electrons and ruin transistor uniformity). To build billions of identical nanoscale switches, EGS must be melted and recrystallized into one continuous **monocrystalline lattice** using either **Czochralski (CZ)** or **Float-Zone (FZ)** growth.

---

## A. Czochralski (CZ) Technique vs. B. Silicon Float-Zone (FZ) Process

![Czochralski (CZ) Technique vs. Silicon Float-Zone (FZ) Process](../assets/crystal_growth_cz_fz.svg)

| Property | **A. Czochralski (CZ) Technique** | **B. Silicon Float-Zone (FZ) Process** |
| :--- | :--- | :--- |
| **Mechanism** | Polycrystalline EGS melts in a rotating **fused-quartz (`SiO2`) crucible** (~1425 °C); a rotating single-crystal seed dips in and slowly pulls a cylindrical boule upward. | Crucible-free vertical EGS rod; a localized **RF induction coil** melts a narrow liquid zone held by **surface tension**, sweeping impurities upward/outward as it travels. |
| **Crucible Contact** | Yes — quartz crucible slowly dissolves trace **oxygen** (~\\( 10^{18} \text{ atoms/cm}^3 \\)) into the melt. | **None** — ~100× lower oxygen & carbon contamination. |
| **Max Wafer Diameter** | **300 mm** (industry standard; higher dies per wafer). | Typically **≤ 200 mm** (surface tension limits molten zone width). |
| **Electrical Resistivity** | Low–moderate (controlled by deliberate melt doping). | **Ultra-high resistivity** (nearly intrinsic purity). |
| **Cost & Primary Use** | Lower cost per mm²; **~90%+ of all wafers** — CPUs, GPUs, AI accelerators, DRAM, NAND. | Higher cost; **high-voltage power devices (IGBTs), RF/mmWave, radiation & particle detectors**. |

---

## Dopant Segregation Along an Ingot (Scheil–Gulliver Equation)

> **Predict Before You Read**: During Czochralski pulling, intentional dopants (like Boron for *p*-type or Phosphorus for *n*-type) are mixed into the molten silicon. Why does the dopant concentration **rise** from the top (seed end) toward the bottom (tail end) of the boule—and why does **Boron** produce far more uniform wafers than **Phosphorus**?

Most dopant atoms prefer staying in the liquid melt rather than entering the solid crystal lattice. The ratio of solid-to-liquid concentration at the freezing interface is the **equilibrium segregation coefficient** \\( k\_0 = C\_s / C\_l < 1 \\). As the solidified fraction \\( f\_s \in [0, 1) \\) increases, rejected dopant atoms accumulate in the shrinking remaining melt according to the **Scheil–Gulliver equation**:

\\[
C\_s(f\_s) = k\_0 \cdot C\_0 \cdot (1 - f\_s)^{k\_0 - 1}
\\]

- **Phosphorus** (\\( k\_0 = 0.35 \\)): Strongly rejected into the melt → concentration at \\( f\_s = 0.8 \\) surges to **~2.85×** the seed-end concentration!
- **Boron** (\\( k\_0 = 0.80 \\)): Nearly neutral segregation → concentration at \\( f\_s = 0.8 \\) rises by only **~1.38×**, giving much tighter resistivity uniformity across all sliced wafers!

---

## C++20 vs. Rust Verified Physics Model (Scheil Segregation & Moore/Rock Scaling)

Both zero-warning programs below store a 5-slice axial ingot profile in a flat inline array (`std::array<double, 5>` / `[f64; 5]`, **40 bytes on the stack**), verify Boron's tighter uniformity vs. Phosphorus under the Scheil–Gulliver equation, and verify Moore's Law vs. Rock's Law over 20 years.

### C++20 (`std::array` Axial Segregation Profile & Scaling Laws)

```cpp
#include <array>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <iostream>

// Scheil-Gulliver equation: solid dopant concentration Cs(fs) / C0
double scheil_ratio(double k0, double fs) {
    return k0 * std::pow(1.0 - fs, k0 - 1.0);
}

int main() {
    constexpr std::array<double, 5> fractions{0.0, 0.2, 0.4, 0.6, 0.8};
    static_assert(sizeof(fractions) == 40);

    constexpr double K0_PHOSPHORUS = 0.35;  // n-type: strong melt rejection
    constexpr double K0_BORON = 0.80;       // p-type: near-uniform axial profile

    std::array<double, 5> p_profile{};
    std::array<double, 5> b_profile{};
    for (std::size_t i = 0; i < fractions.size(); ++i) {
        p_profile[i] = scheil_ratio(K0_PHOSPHORUS, fractions[i]);
        b_profile[i] = scheil_ratio(K0_BORON, fractions[i]);
    }

    // Tail-to-seed uniformity ratio (fs = 0.8 vs fs = 0.0)
    const double p_spread = p_profile.back() / p_profile.front();
    const double b_spread = b_profile.back() / b_profile.front();
    assert(p_spread > 2.8 && p_spread < 2.9);   // ~2.85x buildup for Phosphorus
    assert(b_spread > 1.35 && b_spread < 1.40); // ~1.38x buildup for Boron
    assert(b_spread < p_spread);

    // Moore's Law (2-yr doubling) vs. Rock's Law (4-yr fab cost doubling) over 20 years
    const double moore_20y = std::pow(2.0, 20.0 / 2.0);
    const double rock_20y = std::pow(2.0, 20.0 / 4.0);
    assert(std::fabs(moore_20y - 1024.0) < 1e-9);
    assert(std::fabs(rock_20y - 32.0) < 1e-9);

    std::cout << "C++ Scheil tail/seed spread: P=" << p_spread << "x, B=" << b_spread
              << "x | 20yr Moore=" << moore_20y << "x, Rock=" << rock_20y << "x\n";
    return 0;
}
```

### Rust (`[f64; 5]` Axial Segregation Profile & Scaling Laws)

```rust
use std::mem::size_of;

// Scheil-Gulliver equation: solid dopant concentration Cs(fs) / C0
fn scheil_ratio(k0: f64, fs: f64) -> f64 {
    k0 * (1.0 - fs).powf(k0 - 1.0)
}

fn main() {
    let fractions: [f64; 5] = [0.0, 0.2, 0.4, 0.6, 0.8];
    assert_eq!(size_of::<[f64; 5]>(), 40);

    const K0_PHOSPHORUS: f64 = 0.35; // n-type: strong melt rejection
    const K0_BORON: f64 = 0.80;      // p-type: near-uniform axial profile

    let mut p_profile = [0.0f64; 5];
    let mut b_profile = [0.0f64; 5];
    for (i, &fs) in fractions.iter().enumerate() {
        p_profile[i] = scheil_ratio(K0_PHOSPHORUS, fs);
        b_profile[i] = scheil_ratio(K0_BORON, fs);
    }

    // Tail-to-seed uniformity ratio (fs = 0.8 vs fs = 0.0)
    let p_spread = p_profile[4] / p_profile[0];
    let b_spread = b_profile[4] / b_profile[0];
    assert!(p_spread > 2.8 && p_spread < 2.9);   // ~2.85x buildup for Phosphorus
    assert!(b_spread > 1.35 && b_spread < 1.40); // ~1.38x buildup for Boron
    assert!(b_spread < p_spread);

    // Moore's Law (2-yr doubling) vs. Rock's Law (4-yr fab cost doubling) over 20 years
    let moore_20y = 2.0f64.powf(20.0 / 2.0);
    let rock_20y = 2.0f64.powf(20.0 / 4.0);
    assert!((moore_20y - 1024.0).abs() < 1e-9);
    assert!((rock_20y - 32.0).abs() < 1e-9);

    println!(
        "Rust Scheil tail/seed spread: P={:.2}x, B={:.2}x | 20yr Moore={:.0}x, Rock={:.0}x",
        p_spread, b_spread, moore_20y, rock_20y
    );
}
```

---

## Where This Shows Up in Real Systems

- **Why CZ's "oxygen impurity" is actually a superpower for logic chips**: Trace oxygen dissolved from the quartz crucible precipitates deep inside the wafer bulk during thermal annealing—forming **internal gettering** sites that trap stray metallic contaminants (Fe, Cu) *away* from the nanometer-thin active transistor layer at the top surface!
- **Why wafer diameter stopped at 300 mm**: Moving from 300 mm to 450 mm wafers hit **Rock's Law** head-on—the tens of billions in new lithography and handling tooling outweighed the die-area gain, pushing the industry toward **EUV lithography (Ch 3.2)** and **chiplets / HBM 3D stacking (Ch 3.3)** instead.
- **Why FZ still matters**: Modern EV inverters, grid HVDC switches, and CERN-class silicon detectors need ultra-high breakdown voltage and carrier lifetimes that only crucible-free Float-Zone silicon delivers.
