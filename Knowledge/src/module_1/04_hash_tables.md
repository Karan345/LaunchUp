# 1.4 Hash Tables

> **Core Concept**: Separate chaining (`std::unordered_map`) hides a linked list inside every hash bucket, guaranteeing pointer chasing on every lookup. **Flat open addressing** packs keys and values directly into one contiguous array so collision probing scans adjacent slots inside the **same 64-byte cache line**.

---

## Separate Chaining vs. Flat Open Addressing

When two keys hash to the same bucket index `h(k) & (cap - 1)`, a hash table must resolve the collision:

1. **Separate Chaining** (mandated by C++'s `std::unordered_map` pointer-stability guarantee): Each bucket stores a pointer to a heap-allocated linked list of nodes. Every insertion calls `malloc`/`new`, every node carries a `next` pointer + cached hash + allocator header (~32–48 bytes per `(int32_t, int32_t)` pair), and every lookup chases at least one cold pointer.
2. **Open Addressing with Linear Probing**: There are **zero per-entry heap allocations**. Every `(key, value, state)` slot lives directly inside one flat contiguous array. On a collision at `idx`, we simply check `(idx + 1) & mask`, `(idx + 2) & mask`, …—which are **already sitting in the L1 cache line** fetched for `idx`!

![Hash Table Collisions: Separate Chaining vs. Flat Open Addressing](../assets/hash_table_probing.svg)

---

## Load Factor Thresholds & Why Deletion Needs Tombstones

Let \\( \lambda = n / m \\) be the **load factor** (occupied entries \\( n \\) divided by total slots \\( m \\)). Under linear probing with a uniform hash function, Knuth's classic analysis gives the expected probe count:

\\[
E[\text{probes}\_{\text{hit}}] \approx \frac{1}{2}\left(1 + \frac{1}{1 - \lambda}\right), \qquad E[\text{probes}\_{\text{miss}}] \approx \frac{1}{2}\left(1 + \frac{1}{(1 - \lambda)^2}\right)
\\]

| Load Factor \\( \lambda \\) | Avg. Hit Probes | Avg. Miss Probes | Hardware Behavior |
| :--- | :--- | :--- | :--- |
| **0.50** | ~1.5 | ~2.5 | Almost always 1 cache line |
| **0.70** | ~2.2 | ~6.1 | Fast; common resize threshold |
| **0.90** | ~5.5 | **~50.5** | Severe primary clustering! |

Because miss probes blow up quadratically as \\( \lambda \to 1 \\), open-addressed tables rehash to `2×` capacity once \\( \lambda \\) crosses **0.70–0.875** (note: `Tombstone` slots also count toward probe length and must be cleared during rehash!).

> **Predict Before You Read**: Suppose keys `19`, `35`, and `51` all hash to `slot[3]`, landing in `slot[3]`, `slot[4]`, and `slot[5]`. If you erase `35` by resetting `slot[4]` back to `Empty`, what happens when you later search for `51`?

Resetting `slot[4]` to `Empty` **breaks the probe chain**: `lookup(51)` starts at `slot[3]`, sees `Empty` at `slot[4]`, and falsely concludes `51` is not in the table! Marking `slot[4]` as **`Tombstone`** tells `lookup` *"keep probing"*, while telling `insert` *"you may reuse this slot once you confirm the key isn't further down the chain."*

---

## C++20 vs. Rust Memory Comparison

Both implementations below store each slot in **exactly 12 bytes** (`5` full key-value slots per 64-byte cache line!) with zero per-entry heap allocations:
- **C++20**: `struct Slot { int32_t key; int32_t value; State state; }` → `4 + 4 + 1 + 3B tail pad = 12 bytes`.
- **Rust**: `enum Slot { Empty, Tombstone, Occupied { key: i32, value: i32 } }` → `1B discriminant + 3B pad + 4B key + 4B value = 12 bytes`—a tagged union where the compiler guarantees you can never read `key`/`value` from an `Empty` or `Tombstone` slot!

### C++20 (Flat Open-Addressed Hash Table with Linear Probing & Tombstones)

```cpp
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <vector>

enum class SlotState : uint8_t { Empty, Tombstone, Occupied };

struct Slot {
    int32_t key = 0;
    int32_t value = 0;
    SlotState state = SlotState::Empty;
};

class FlatHashMap {
    std::vector<Slot> slots_;
    std::size_t len_ = 0;
    std::size_t used_ = 0;  // Occupied + Tombstone (triggers rehash at >70%)

    static std::size_t hash_key(int32_t k) {
        // Knuth multiplicative hash spreads keys cleanly across power-of-two buckets
        return static_cast<std::size_t>(static_cast<uint32_t>(k) * 2654435761u);
    }

    void rehash(std::size_t new_cap) {
        std::vector<Slot> old = std::move(slots_);
        slots_.assign(new_cap, Slot{});
        len_ = 0;
        used_ = 0;
        for (const Slot& s : old) {
            if (s.state == SlotState::Occupied) {
                insert(s.key, s.value);
            }
        }
    }

public:
    explicit FlatHashMap(std::size_t cap = 16) : slots_(cap) {
        assert(cap > 0 && (cap & (cap - 1)) == 0);
    }

    void insert(int32_t key, int32_t value) {
        if ((used_ + 1) * 10 >= slots_.size() * 7) {
            rehash(slots_.size() * 2);
        }
        const std::size_t mask = slots_.size() - 1;
        std::size_t idx = hash_key(key) & mask;
        std::optional<std::size_t> first_tombstone;

        while (true) {
            Slot& s = slots_[idx];
            if (s.state == SlotState::Empty) {
                const std::size_t target = first_tombstone.value_or(idx);
                if (!first_tombstone.has_value()) ++used_;
                slots_[target] = Slot{key, value, SlotState::Occupied};
                ++len_;
                return;
            }
            if (s.state == SlotState::Tombstone) {
                if (!first_tombstone.has_value()) first_tombstone = idx;
            } else if (s.key == key) {
                s.value = value;
                return;
            }
            idx = (idx + 1) & mask;
        }
    }

    std::optional<int32_t> get(int32_t key) const {
        const std::size_t mask = slots_.size() - 1;
        std::size_t idx = hash_key(key) & mask;
        while (true) {
            const Slot& s = slots_[idx];
            if (s.state == SlotState::Empty) return std::nullopt;
            if (s.state == SlotState::Occupied && s.key == key) return s.value;
            idx = (idx + 1) & mask;
        }
    }

    bool erase(int32_t key) {
        const std::size_t mask = slots_.size() - 1;
        std::size_t idx = hash_key(key) & mask;
        while (true) {
            Slot& s = slots_[idx];
            if (s.state == SlotState::Empty) return false;
            if (s.state == SlotState::Occupied && s.key == key) {
                s.state = SlotState::Tombstone;
                --len_;
                return true;
            }
            idx = (idx + 1) & mask;
        }
    }

    std::size_t len() const { return len_; }
    std::size_t capacity() const { return slots_.size(); }
    const Slot* data() const { return slots_.data(); }
};

int main() {
    static_assert(sizeof(Slot) == 12);  // 5 slots fit inside one 64B cache line!

    FlatHashMap map(16);
    // Insert 30 keys to exercise collisions, probing, and automatic 70% rehash
    for (int32_t k = 0; k < 30; ++k) {
        map.insert(k * 16 + 3, k * 100);
    }
    assert(map.len() == 30 && map.capacity() == 64);

    // Delete every even entry (leaves Tombstones), then verify odd entries survive probing
    for (int32_t k = 0; k < 30; k += 2) {
        assert(map.erase(k * 16 + 3));
        assert(!map.get(k * 16 + 3).has_value());
    }
    for (int32_t k = 1; k < 30; k += 2) {
        assert(map.get(k * 16 + 3) == k * 100);
    }

    const auto stride = reinterpret_cast<std::uintptr_t>(&map.data()[1]) -
                        reinterpret_cast<std::uintptr_t>(&map.data()[0]);
    assert(stride == 12);

    std::cout << "C++ sizeof(Slot)=" << sizeof(Slot) << "B, stride=" << stride
              << "B, live=" << map.len() << "/" << map.capacity() << "\n";
    return 0;
}
```

### Rust (Flat Open-Addressed `enum Slot` Tagged Union with Linear Probing)

```rust
use std::mem::size_of;

#[derive(Clone, Copy)]
enum Slot {
    Empty,
    Tombstone,
    Occupied { key: i32, value: i32 },
}

struct FlatHashMap {
    slots: Vec<Slot>,
    len: usize,
    used: usize, // Occupied + Tombstone (rehash at >= 70% load)
}

impl FlatHashMap {
    fn new(cap: usize) -> Self {
        assert!(cap > 0 && cap.is_power_of_two());
        Self {
            slots: vec![Slot::Empty; cap],
            len: 0,
            used: 0,
        }
    }

    fn hash_key(k: i32) -> usize {
        (k as u32).wrapping_mul(2_654_435_761) as usize
    }

    fn rehash(&mut self, new_cap: usize) {
        let old = std::mem::replace(&mut self.slots, vec![Slot::Empty; new_cap]);
        self.len = 0;
        self.used = 0;
        for slot in old {
            if let Slot::Occupied { key, value } = slot {
                self.insert(key, value);
            }
        }
    }

    fn insert(&mut self, key: i32, value: i32) {
        if (self.used + 1) * 10 >= self.slots.len() * 7 {
            self.rehash(self.slots.len() * 2);
        }
        let mask = self.slots.len() - 1;
        let mut idx = Self::hash_key(key) & mask;
        let mut first_tombstone: Option<usize> = None;

        loop {
            match self.slots[idx] {
                Slot::Empty => {
                    let target = first_tombstone.unwrap_or(idx);
                    if first_tombstone.is_none() {
                        self.used += 1;
                    }
                    self.slots[target] = Slot::Occupied { key, value };
                    self.len += 1;
                    return;
                }
                Slot::Tombstone => {
                    if first_tombstone.is_none() {
                        first_tombstone = Some(idx);
                    }
                }
                Slot::Occupied { key: k, .. } if k == key => {
                    self.slots[idx] = Slot::Occupied { key, value };
                    return;
                }
                Slot::Occupied { .. } => {}
            }
            idx = (idx + 1) & mask;
        }
    }

    fn get(&self, key: i32) -> Option<i32> {
        let mask = self.slots.len() - 1;
        let mut idx = Self::hash_key(key) & mask;
        loop {
            match self.slots[idx] {
                Slot::Empty => return None,
                Slot::Occupied { key: k, value } if k == key => return Some(value),
                _ => idx = (idx + 1) & mask,
            }
        }
    }

    fn remove(&mut self, key: i32) -> bool {
        let mask = self.slots.len() - 1;
        let mut idx = Self::hash_key(key) & mask;
        loop {
            match self.slots[idx] {
                Slot::Empty => return false,
                Slot::Occupied { key: k, .. } if k == key => {
                    self.slots[idx] = Slot::Tombstone;
                    self.len -= 1;
                    return true;
                }
                _ => idx = (idx + 1) & mask,
            }
        }
    }
}

fn main() {
    // Rust's tagged enum compiles to the exact same 12-byte flat slot as C++!
    assert_eq!(size_of::<Slot>(), 12);

    let mut map = FlatHashMap::new(16);
    for k in 0..30 {
        map.insert(k * 16 + 3, k * 100);
    }
    assert_eq!(map.len, 30);
    assert_eq!(map.slots.len(), 64);

    for k in (0..30).step_by(2) {
        assert!(map.remove(k * 16 + 3));
        assert_eq!(map.get(k * 16 + 3), None);
    }
    for k in (1..30).step_by(2) {
        assert_eq!(map.get(k * 16 + 3), Some(k * 100));
    }

    let stride = (&map.slots[1] as *const Slot as usize) - (&map.slots[0] as *const Slot as usize);
    assert_eq!(stride, 12);

    println!(
        "Rust size_of::<Slot>()={}B, stride={}B, live={}/{}",
        size_of::<Slot>(),
        stride,
        map.len,
        map.slots.len()
    );
}
```

---

## Where This Shows Up in Real Systems

- **Google Abseil (`absl::flat_hash_map`) & Rust `std::collections::HashMap` (`hashbrown`)**: Both use **SwissTable**—a flat open-addressed table that separates a compact array of **1-byte control metadata** (`H2` 7-bit hash fingerprints + Empty/Deleted flags) from the `(K, V)` slot array. A single **SSE2 / NEON SIMD instruction** compares 16 control bytes in parallel, matching candidate slots in ~2–3 cycles and sustaining up to **87.5% load factor**!
- **Why C++ `std::unordered_map` is slow**: The C++ standard requires that inserting new elements never invalidates pointers/references to existing elements, effectively forbidding flat open addressing in the standard library—which is why performance-critical C++ codebases drop in `absl::flat_hash_map` or `ankerl::unordered_dense`.
