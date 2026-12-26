# 3.2 Wafer Processing: Oxidation, Lithography, Etching & Doping

> **Core Concept**: After Ch 3.1 slices a monocrystalline silicon boule into polished 300 mm wafers, a fab builds billions of transistors by repeating **one 5-step loop**—**Oxidation/Deposition → Photolithography → Etching → Ion Implantation → CMP Planarization**—50 to 100+ times per chip, bounded by the **Rayleigh diffraction limit** and **Poisson defect yield**.

---

## The 5-Step Front-End-Of-Line (FEOL) Loop

Every nanometer-scale transistor and every copper wire sitting above it is sculpted layer by layer from the same core loop:

1. **Thermal Oxidation & Thin-Film Deposition**: Grow an ultra-thin insulating silicon dioxide (\\( \text{SiO}_2 \\)) or high-\\( \kappa \\) dielectric layer (via thermal oxidation, CVD, or atomic-layer deposition **ALD**), then spin-coat light-sensitive **photoresist** on top.
2. **Photolithography (Exposure & Develop)**: Shine deep-ultraviolet (**193 nm ArF DUV**) or extreme-ultraviolet (**13.5 nm EUV**) light through a circuit **photomask** (reticle), transferring the pattern into the resist. Developing washes away exposed (positive) or unexposed (negative) resist.
3. **Etching (Wet vs. Dry Plasma RIE)**: Carve away the exposed underlying film. Isotropic wet chemicals undercut sideways; modern sub-10 nm nodes rely on **anisotropic dry plasma etching (RIE)** firing directional ions straight down to carve vertical nanometer walls.
4. **Doping (Ion Implantation & Anneal)**: Accelerate Boron (*p*-type) or Phosphorus/Arsenic (*n*-type) ions into exposed silicon to tune conductivity and form transistor source/drain junctions, followed by a millisecond **rapid thermal anneal (RTA)** to repair lattice damage and activate dopants.
5. **Metallization & CMP Planarization**: Fill trenches with copper/cobalt/tungsten, then use **Chemical-Mechanical Planarization (CMP)** to polish the wafer optically flat so the next layer's EUV focus (depth of focus is just tens of nanometers!) stays razor-sharp.

![The 5-Step Wafer Processing Loop](../assets/wafer_processing_loop.svg)

---

## Optical Resolution Limit (Rayleigh's Equation)

How small a feature can a scanner print in a single exposure? Diffraction physics sets a hard floor via the **Rayleigh equation**:

\\[
R = k\_1 \cdot \frac{\lambda}{\text{NA}}
\\]

- **\\( \lambda \\)**: Light wavelength (`193 nm` for ArF DUV vs. **`13.5 nm`** for EUV—a **14× wavelength shrink**!).
- **\\( \text{NA} \\)**: Numerical aperture of the projection lens/mirror (`1.35` for water-immersion DUV, `0.33` for standard EUV, **`0.55`** for High-NA EUV).
- **\\( k\_1 \\)**: Process factor (theoretical single-exposure floor \\( k\_1 \ge 0.25 \\); typically ~`0.30` in production).

| Scanner Generation | Wavelength \\( \lambda \\) | Numerical Aperture (NA) | Min Single-Exposure Half-Pitch (\\( k\_1 = 0.30 \\)) |
| :--- | :--- | :--- | :--- |
| **193i ArF Immersion (DUV)** | `193 nm` | `1.35` | **~42.9 nm** *(requires costly multi-patterning below 14 nm)* |
| **0.33 NA EUV (Low-NA)** | `13.5 nm` | `0.33` | **~12.3 nm** *(workhorse of 7 nm → 2 nm nodes)* |
| **0.55 NA EUV (High-NA)** | `13.5 nm` | `0.55` | **~7.4 nm** *(sub-2 nm / A14 era; ~\$380M per scanner!)* |

---

## Defect Density & Why Giant GPUs Split Into Chiplets (Poisson Yield)

> **Predict Before You Read**: Suppose a leading-edge 300 mm wafer has a tiny random defect density of \\( D\_0 = 0.08 \text{ defects/cm}^2 \\). Why does splitting one reticle-limit **`800 mm²`** monolithic AI GPU into four **`200 mm²`** chiplets jump the percentage of defect-free working dies from **~53% to ~85%**?

Even in an ISO Class 1 cleanroom, microscopic crystal or particle defects land randomly across a wafer. Under the classic **Poisson yield model**, the probability that a die of area \\( A \\) (in \\( \text{cm}^2 \\)) receives **zero** fatal defects decays **exponentially** with area:

\\[
Y\_{\text{Poisson}} = e^{-D\_0 \cdot A}, \qquad \text{Dies/Wafer} \approx \left\lfloor \frac{\pi d^2}{4A} - \frac{\pi d}{\sqrt{2A}} \right\rfloor
\\]

One single random defect anywhere inside an `800 mm²` (`8.0 cm²`) monolithic die ruins **all `800 mm²`** of silicon; the same single defect inside a `200 mm²` (`2.0 cm²`) chiplet ruins only **one quarter** of the area while the other three chiplets ship at full value!

---

## C++20 vs. Rust Verified Physics Model (Rayleigh Resolution & 300 mm Wafer Yield)

Both zero-warning programs below compute single-exposure Rayleigh resolution across scanner generations and compare **monolithic `800 mm²` dies vs. `200 mm²` chiplets** on a `300 mm` wafer (`D_0 = 0.08 defects/cm²`).

### C++20 (Rayleigh Resolution & Poisson Chiplet Yield Model)

```cpp
#include <cassert>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <numbers>

struct LithoScanner {
    double lambda_nm;
    double na;
    double half_pitch_nm(double k1 = 0.30) const { return k1 * lambda_nm / na; }
};

struct WaferYield {
    int gross_dies;
    double yield_prob;
    double good_dies;
};

// Standard 300mm wafer gross-die approximation + Poisson yield (A in mm^2, d0 in defects/cm^2)
WaferYield model_wafer_300mm(double die_area_mm2, double d0_per_cm2) {
    constexpr double D_MM = 300.0;
    const double pi = std::numbers::pi;
    const double gross = (pi * D_MM * D_MM) / (4.0 * die_area_mm2) -
                         (pi * D_MM) / std::sqrt(2.0 * die_area_mm2);
    const int gross_int = static_cast<int>(std::floor(gross));
    const double area_cm2 = die_area_mm2 / 100.0;
    const double y = std::exp(-d0_per_cm2 * area_cm2);
    return {gross_int, y, static_cast<double>(gross_int) * y};
}

int main() {
    constexpr LithoScanner duv_193i{193.0, 1.35};
    constexpr LithoScanner euv_low_na{13.5, 0.33};
    constexpr LithoScanner euv_high_na{13.5, 0.55};

    assert(duv_193i.half_pitch_nm() > 42.0 && duv_193i.half_pitch_nm() < 44.0);
    assert(euv_low_na.half_pitch_nm() > 12.0 && euv_low_na.half_pitch_nm() < 12.5);
    assert(euv_high_na.half_pitch_nm() > 7.3 && euv_high_na.half_pitch_nm() < 7.5);

    constexpr double D0 = 0.08;  // 0.08 defects per cm^2
    const auto mono_800 = model_wafer_300mm(800.0, D0);
    const auto chiplet_200 = model_wafer_300mm(200.0, D0);

    // Splitting 800 mm^2 -> 200 mm^2 lifts yield from ~52.7% to ~85.2%!
    assert(mono_800.yield_prob > 0.52 && mono_800.yield_prob < 0.54);
    assert(chiplet_200.yield_prob > 0.85 && chiplet_200.yield_prob < 0.86);
    assert(chiplet_200.good_dies > 4.0 * mono_800.good_dies);  // More good silicon area too!

    std::cout << "C++ High-NA EUV R=" << euv_high_na.half_pitch_nm() << "nm | "
              << "800mm2 yield=" << (mono_800.yield_prob * 100.0) << "% (" << mono_800.good_dies
              << " good) vs 200mm2 yield=" << (chiplet_200.yield_prob * 100.0) << "% ("
              << chiplet_200.good_dies << " good)\n";
    return 0;
}
```

### Rust (Rayleigh Resolution & Poisson Chiplet Yield Model)

```rust
use std::f64::consts::PI;

struct LithoScanner {
    lambda_nm: f64,
    na: f64,
}

impl LithoScanner {
    fn half_pitch_nm(&self, k1: f64) -> f64 {
        k1 * self.lambda_nm / self.na
    }
}

struct WaferYield {
    gross_dies: i32,
    yield_prob: f64,
    good_dies: f64,
}

// Standard 300mm wafer gross-die approximation + Poisson yield (A in mm^2, d0 in defects/cm^2)
fn model_wafer_300mm(die_area_mm2: f64, d0_per_cm2: f64) -> WaferYield {
    const D_MM: f64 = 300.0;
    let gross = (PI * D_MM * D_MM) / (4.0 * die_area_mm2)
        - (PI * D_MM) / (2.0 * die_area_mm2).sqrt();
    let gross_dies = gross.floor() as i32;
    let area_cm2 = die_area_mm2 / 100.0;
    let yield_prob = (-d0_per_cm2 * area_cm2).exp();
    WaferYield {
        gross_dies,
        yield_prob,
        good_dies: (gross_dies as f64) * yield_prob,
    }
}

fn main() {
    let duv_193i = LithoScanner { lambda_nm: 193.0, na: 1.35 };
    let euv_low_na = LithoScanner { lambda_nm: 13.5, na: 0.33 };
    let euv_high_na = LithoScanner { lambda_nm: 13.5, na: 0.55 };

    assert!((duv_193i.half_pitch_nm(0.30) - 42.89).abs() < 0.1);
    assert!((euv_low_na.half_pitch_nm(0.30) - 12.27).abs() < 0.1);
    assert!((euv_high_na.half_pitch_nm(0.30) - 7.36).abs() < 0.1);

    const D0: f64 = 0.08; // 0.08 defects per cm^2
    let mono_800 = model_wafer_300mm(800.0, D0);
    let chiplet_200 = model_wafer_300mm(200.0, D0);

    // Splitting 800 mm^2 -> 200 mm^2 lifts yield from ~52.7% to ~85.2%!
    assert!(mono_800.yield_prob > 0.52 && mono_800.yield_prob < 0.54);
    assert!(chiplet_200.yield_prob > 0.85 && chiplet_200.yield_prob < 0.86);
    assert!(chiplet_200.good_dies > 4.0 * mono_800.good_dies);
    assert!(chiplet_200.gross_dies > 4 * mono_800.gross_dies);

    println!(
        "Rust High-NA EUV R={:.2}nm | 800mm2 yield={:.1}% ({:.1} good) vs 200mm2 yield={:.1}% ({:.1} good)",
        euv_high_na.half_pitch_nm(0.30),
        mono_800.yield_prob * 100.0,
        mono_800.good_dies,
        chiplet_200.yield_prob * 100.0,
        chiplet_200.good_dies
    );
}
```

---

## Where This Shows Up in Real Systems

- **Why NVIDIA Blackwell, AMD EPYC/MI300, and Apple M-Ultra use multi-die chiplets**: EUV lithography caps a single reticle exposure at ~`858 mm²`, and Poisson yield plummets near that limit—bonding smaller, high-yield chiplets over a silicon interposer (TSMC CoWoS) beats both limits at once.
- **Why SRAM doesn't shrink as fast as logic**: Logic gates moved from planar MOSFETs → **FinFET** → **Gate-All-Around (GAA) nanosheets**, while 6T SRAM cells remain constrained by minimum metal pitch and transistor matching—directly leading into **Ch 3.3 (SRAM, DRAM & HBM: The Silicon Energy Wall)**!
- **Why leading-edge fabs cost \$20B+ (Rock's Law)**: A single ASML EUV scanner shoots molten tin droplets with a CO2 laser 50,000 times/second in a vacuum to generate `13.5 nm` plasma light reflected off atomic-flatness Bragg mirrors—every layer you add multiplies capital cost and cycle time.
