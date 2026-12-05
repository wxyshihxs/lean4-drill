# `lean4-drill` — Interactive Lean 4 Terminal Trainer, Unicode Helper & Proof Auditor

A **zero-dependency** Python CLI tool designed to make learning Lean 4 fast, fun, and approachable—even before you install `elan` or VS Code.

- **Interactive Tactic Trainer (`play`)**: Practice reading Lean 4 goal states (`⊢ ...`) and typing the right tactic (`rw`, `intro`, `constructor`, `apply`, `rfl`, `exact`) with step-by-step hints and streak tracking.
- **Tactic Cheat-Sheet (`tactic`)**: Instant terminal reference for 14 core Lean 4 tactics with before/after goal states and minimal working examples.
- **Unicode Shortcut Helper & Converter (`unicode` / `convert`)**: Look up or batch-convert Lean backslash escapes (`\forall`, `\exists`, `\to`, `\iff`, `\and`, `\ne`, `\N`, `\<...\>`) into copy-ready Unicode.
- **Quick Proof Trust Auditor (`audit`)**: Scan any `.lean` file for `sorry`, `admit`, custom `axiom`, `unsafe`, and `@[implemented_by]` overrides (and optionally invoke local `lean` with `--compile`).

Want to compile real Lean 4 proofs right in your browser with zero setup? Try the interactive WebAssembly playground at **[leanproofs.com/playground](https://leanproofs.com/playground?lesson=first-proof&tutor=1)**.

---

## Install

Requires **Python 3.9+** (zero external dependencies).

```bash
git clone https://github.com/wxyshihxs/lean4-drill.git
cd lean4-drill
pip install .
```

Or run directly without installing:

```bash
python3 -m lean4_drill.cli play
```

---

## Usage Examples

### 1. Play the interactive goal-state tactic game

```bash
lean4-drill play
```

```text
[1/6] Transitivity of Equality
  theorem equality_rewrite (a b c : Nat) (hab : a = b) (hbc : b = c) : a = c

Current goal (step 1/2):
  a b c : Nat
  hab : a = b
  hbc : b = c
  ⊢ a = c
tactic> rw [hab]
  ✓ Nice move!

Current goal (step 2/2):
  a b c : Nat
  hab : a = b
  hbc : b = c
  ⊢ b = c
tactic> exact hbc
  ✓ Nice move!

Goals accomplished! (Streak: 1)
```

### 2. Look up a Lean 4 tactic

```bash
lean4-drill tactic rw
lean4-drill tactic induction
lean4-drill tactic          # list all 14 core tactics
```

### 3. Convert Lean backslash escapes to Unicode

```bash
lean4-drill convert '\forall n \in \N, n = n \and \not (n \ne n)'
# → ∀ n ∈ ℕ, n = n ∧ ¬ (n ≠ n)

lean4-drill unicode arrow   # search shortcuts
```

### 4. Audit a `.lean` file for `sorry` / custom `axiom`

```bash
lean4-drill audit MyProof.lean
lean4-drill audit MyProof.lean --compile --json
```

> Note: `audit` performs a fast static scan for obvious escape hatches (`sorry`, `admit`, custom `axiom`, `unsafe`). For formal soundness, always check with Lean's kernel (`lean` / `#print axioms` / `lake comparator`).

---

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT License.
