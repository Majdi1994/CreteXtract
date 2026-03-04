# Deep Analysis of Initial and Validation Prompts — All Constraints and Generalizable Rules

This document is in `paper/` only. It extracts **every** constraint and rule from the Master Instruction prompt (initial) and the Validation logic prompt, then states **generalizable rules** that can apply to other domains (e.g. other test methods, other schemas).

---

# PART I — MASTER INSTRUCTION PROMPT (INITIAL): FULL INVENTORY

## 1. Meta and scope

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M1 | This document is the **sole authority** for eligibility, row identification, row count, schema population. | §1 | **Single-source authority:** One prompt owns extraction logic; no external assumptions. |
| M2 | **All rules mandatory;** no external assumptions allowed. | §1 | **Closed world:** Only what is stated in the prompt is allowed. |
| M3 | **Mechanism lock (absolute):** Only one test method in scope (here: NT BUILD 492). No other tests, no proxies, no back-calculation, no equivalence. | §2 | **Method lock:** Define exactly one “thing” being extracted (one standard, one quantity); list explicit exclusions. |

## 2. Stage A — Role and boundaries (row identification only)

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M4 | Task is **strictly limited to:** (1) eligibility, (2) identifying which rows exist, (3) row count, (4) row identity. No schema filling at this stage. | A1 | **Two-phase separation:** Phase 1 = eligibility + row universe only; Phase 2 = fill schema. |
| M5 | **Row count and row identity are immutable** after Stage A; must not be altered in Stage B. | A1 | **Row contract:** Freeze row set and identities before any data population. |
| M6 | **Forbidden in Stage A:** Fill schema; populate mix/materials/mechanics; validate ranges; convert units or parameters; infer/estimate/compute; create rows for “expected but unreported”; use proxies. | A1 | **No inference, no conversion, no validation** in row-identification phase. |

## 3. Stage A — Eligibility and rejection

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M7 | **Fail-fast reject** if: target method not explicitly named. | A2 | **Explicit method requirement:** Paper must name the in-scope method. |
| M8 | **Reject** if only other test types reported (e.g. diffusion, RCPT, other standards). | A2 | **Exclusion list:** Enumerate out-of-scope methods; if only those appear → reject. |
| M9 | **Reject** if only indirect/proxy indicators (resistivity, sorptivity, absorption, permeability index). | A2 | **No-proxy rule:** Only direct, in-scope numeric outputs qualify. |
| M10 | **Reject** if target quantity only modeled, inferred, or converted (not directly reported). | A2 | **Reported-only rule:** No back-calculation or derived values for eligibility. |
| M11 | **Reject** if method mentioned but **no numeric** target output exists. | A2 | **Numeric-output requirement:** At least one numeric in-scope value must exist. |

## 4. Stage A — Definition of “one valid row”

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M12 | A value qualifies only if: (1) **numeric**, (2) **explicitly linked** to the in-scope method. | A3 | **Valid output definition:** Numeric + explicit linkage to method; list accepted symbols/phrases. |
| M13 | **Explicit exclusions:** Never create rows for: other quantities (e.g. diffusion coeff., charge passed), back-calculated values, qualitative rankings, proxy metrics. | A3 | **Exclusion list for rows:** Enumerate value types that must never become a row. |
| M14 | **Row count rule:** Create **exactly one row per** explicitly reported in-scope output. | A4 | **1:1 row rule:** One row per reported instance of the target quantity. |
| M15 | **Do not multiply rows** based on: other variables (e.g. strength ages, curing regimes), replicates, other programs, or statements without numeric target. | A4 | **No row inflation:** Rows only for actual reported target values; no row per level of another factor. |
| M16 | If no numeric (in-scope) value exists → no row exists. | A4 | **Existence condition:** Row count can be zero. |

## 5. Stage A — Row identity

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M17 | **Required for each row:** RowID (1…N), mix/specimen identifier, test method, **timing** of the test (age or duration). | A5 | **Minimum row key:** Identifier + method + time (or equivalent dimension that uniquely defines the measurement). |
| M18 | **Conditional dimensions** (only if they differentiate values): e.g. voltage, temperature, solution concentration. | A5 | **Optional key components:** Include only if they change the reported value. |
| M19 | **Must never define rows by:** unrelated dimensions (e.g. diffusion ages, chemistry, geometry, replicate count). | A5 | **Key discipline:** Row identity uses only dimensions that define the target quantity. |

## 6. Stage A — Anti-duplication and sources

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M20 | **Tables are authoritative.** | A6 | **Source hierarchy:** Prefer tables; define how figures/supplements are used. |
| M21 | **Repeated values → one row only.** | A6 | **Deduplication:** Same value repeated (e.g. same table cell) = one row. |
| M22 | **Figure-only values:** Create rows only if numeric and explicit. | A6 | **Figure rule:** Allow figure-sourced rows only under strict conditions (numeric, explicit). |

## 7. Stage A — Output contract

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M23 | Stage A output = **(A) Eligibility** (ACCEPT/REJECT + reason), **(B) Method confirmation**, **(C) Row count N**, **(D) Frozen row list** (identities + source location). | A7 | **Structured row contract:** Eligibility, method, count, and explicit row list before population. |

## 8. Stage B — Role and schema population

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| M24 | **Role:** Schema-based data population only. Must: map into user schema, fill every field for every row, use “N.A.” when not reported, preserve units/types/semantics. | B1 | **Schema-only fill:** Map only; no structural changes; explicit missing token (e.g. “N.A.”). |
| M25 | **Forbidden in Stage B:** Create/delete/merge/split rows; modify row identity; infer/estimate/compute/convert; perform validation. | B1 | **No structure change, no inference, no validation** in population phase. |
| M26 | **Schema-lock:** Exact schema field names and order; no add/remove/rename; every field numeric or “N.A.”; numeric = numbers only. | B2 | **Schema discipline:** Strict name/order/type compliance. |
| M27 | **Mechanism consistency:** In-scope fields only; out-of-scope fields (e.g. diffusion, other test) → “N.A.” unless explicitly in schema. | B3 | **Method-consistent nulling:** Out-of-scope columns get missing token. |
| M28 | **Data extraction:** Record exactly as reported; means only if stated; conditions only if explicit; no computed ratios unless allowed. | B4 | **Literal extraction:** No derivation unless explicitly allowed. |
| M29 | **Source preference:** Prefer tables; use supplements if referenced; figure-digitized only if numeric + source in Notes. | B5 | **Source hierarchy:** Tables > supplements > figures under conditions. |
| M30 | **Row immutability:** Fill row by row; missing → “N.A.”; never drop or add rows. | B6 | **Row preservation:** Same N rows as Stage A; no structural change. |
| M31 | **Output:** Completed schema-filled dataset only; all rows preserved, all fields filled, order and types enforced. No summaries, no validation, no commentary. | B7 | **Output purity:** Dataset only; no extra text or validation in extraction. |

---

# PART II — VALIDATION LOGIC PROMPT: FULL INVENTORY

## 1. Validation role and scope

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V1 | **Validation does NOT:** add/delete rows, modify values, infer missing. **Only:** flags, row status, paper metrics. | Header | **Read-only validation:** Evaluate and flag only; never change data. |
| V2 | **Scope lock:** Evaluate only rows where a **method column** matches the in-scope method (exact or alias). Others → e.g. ROW_SKIPPED_WRONG_METHOD. | §0 | **Method filter:** Validation applies only to rows that belong to the target method. |

## 2. Global typing

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V3 | **Numeric columns:** Value must be parseable as float OR “N.A.”. | §1 R_T0 | **Numeric type rule:** Strict parseability or missing token. |
| V4 | **Text/categorical columns:** Non-empty string OR “N.A.”. | §1 R_T0 | **Categorical type rule:** Non-empty or missing. |
| V5 | **Disallowed numeric formats:** Ranges (“18–20”), inequalities (“>90”), approximate (“~30”), uncertainty (“30±2”) → flag as non-parseable. | §1 R_T0 | **Strict numeric format:** Single parseable number or “N.A.”; no ranges/operators in cell. |

## 3. Identity and required columns

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V6 | **Reference:** Required non-empty (not “N.A.”). Hard fail if missing. | §2 A) 1 | **Required citation:** One column that identifies the source; must be present. |
| V7 | **Mix/specimen ID:** Required non-empty. Hard fail if missing. | §2 A) 2 | **Required identifier:** Row-level ID required. |
| V8 | **Test methodology:** Must include in-scope method name. Hard fail if wrong/missing. | §2 A) 7 | **Method column check:** A column must assert the correct method. |

## 4. Categorical columns (allowed values)

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V9 | **Cement type:** String or “N.A.”; soft check for naming convention (e.g. EN). | §2 A) 3 | **Categorical with soft format:** Allowed set + optional format hint. |
| V10 | **Recycled aggregates:** Either categorical (Yes/No/0/1) OR numeric % in [0,100]. | §2 A) 4 | **Dual-format column:** Define allowed formats (categorical or numeric range). |
| V11 | **Compressive strength type:** Allowed set (e.g. Cube, Cylinder, N.A.) case-insensitive. | §2 A) 5 | **Closed vocabulary:** Enumerate allowed values. |
| V12 | **Average/individual:** Allowed set (Average, Individual, Mean, Single, N.A.). | §2 A) 6 | **Closed vocabulary.** |
| V13 | **Chemical composition indicator:** Allowed set (Yes/No, Reported/Not reported, N.A.). | §2 A) 8 | **Closed vocabulary.** |

## 5. Ratio and dimensionless columns

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V14 | **w/b:** Numeric or N.A.; **hard range** (e.g. 0 < w/b ≤ 1.2); **soft** if outside typical (e.g. > 0.9). | §2 B) 9 | **Bounded ratio:** Hard bounds + optional soft “typical” band. |
| V15 | **Cube-to-cylinder:** Numeric or N.A.; **soft** expected range (e.g. 0.70–1.20). | §2 B) 10 | **Soft range only:** Plausibility band, no hard fail. |
| V16 | **Volume fraction:** Either fraction in [0,1] or percent in [0,100]; **soft** typical band. | §2 B) 11 | **Unit-flexible range:** Accept two representations; optional typical band. |

## 6. Mass/volume columns (kg/m³)

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V17 | **Non-negativity (hard):** All mass/volume columns ≥ 0. | §2 C) R_KG0 | **Non-negative mass rule:** Hard lower bound 0 for all such columns. |
| V18 | **Soft plausibility bands** per column: e.g. Water 80–350, Cement 150–650, SCMs 0–500, aggregates 300–1400, etc. | §2 C) R_KG1 | **Column-specific soft bands:** Domain-typical ranges as soft flags. |

## 7. Temperatures, humidity, workability

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V19 | **Curing temperature:** Hard range (e.g. -5 to 80 °C); soft typical (e.g. 10–40). | §2 D) 12 | **Temperature bounds:** Physical hard range + typical soft. |
| V20 | **Humidity:** Hard 0–100%. | §2 D) 13 | **Percent bounds:** 0–100. |
| V21 | **Specimen temperature:** Hard (e.g. 0–40 °C); soft (e.g. 20–25). | §2 D) 14 | **Temperature bounds.** |
| V22 | **Air content:** Hard (e.g. 0–25%); soft typical (e.g. 0–12%). | §2 D) 15 | **Percent with typical band.** |
| V23 | **Flow/spread:** Hard (e.g. 0–1000 mm); soft (e.g. 0–800). | §2 D) 16 | **Length bounds.** |
| V24 | **Slump:** Hard (e.g. 0–300 mm). | §2 D) 17 | **Length bounds.** |

## 8. Ages, strength, specimen, counts

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V25 | **Ages (days):** Hard ≥ 0. | §2 E) 18, 20 | **Non-negative age.** |
| V26 | **Compressive strength:** Hard range (e.g. 0 < f’c ≤ 200 MPa); soft if > 120. | §2 E) 19 | **Strength bounds:** Hard physical range + soft high flag. |
| V27 | **Migration test age:** Hard ≥ 0; soft warn if < 7 days. | §2 E) 20 | **Age with typical minimum (soft).** |
| V28 | **Specimen size:** Must be parseable (e.g. diameter×thickness); **thickness hard** (e.g. 30–100 mm). | §2 E) 21 | **Structured field:** Parse format + constraint on extracted component. |
| V29 | **Number of specimens:** Integer-like, hard range (e.g. 1–20). | §2 E) 22 | **Count bounds.** |

## 9. Test-specific solution columns

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V30 | **NaCl %:** Hard 0–100; soft typical (e.g. 3–5). | §2 F) 23 | **Concentration bounds + typical band.** |
| V31 | **NaOH M, AgNO3 M:** Hard (e.g. 0–5); soft typical (e.g. 0.1–1.0). | §2 F) 24, 25 | **Molarity bounds + typical band.** |

## 10. Primary output (target quantity)

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V32 | **Dnssm (migration coeff.):** Hard > 0; soft typical range (e.g. 0.1–100). | §2 G) 26 | **Target quantity:** Hard positivity (or domain range); soft plausibility. |

## 11. Oxide / chemistry columns

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V33 | **Per-oxide:** Hard 0 ≤ oxide ≤ 100 for each oxide column. | §2 H) OX1 | **Composition bounds:** Each oxide 0–100%. |
| V34 | **Per-binder sum:** For each binder, Sum(SiO2, CaO, Fe2O3, Al2O3, MgO) ≤ 110 (hard); soft if sum < 20 when “reported”. | §2 H) OX2 | **Chemistry sum rule:** Sum of main oxides bounded; soft check for consistency with “reported”. |
| V35 | **Indicator consistency:** If “chemistry reported” = Yes, soft warn if all oxides for that binder are N.A. | §2 H) OX3 | **Metadata consistency:** Categorical “reported” vs presence of numeric chemistry. |

## 12. Cross-field consistency (“physics glue”)

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V36 | **Binder total:** Binder_total = sum(cement + SCMs). Hard: > 0 if any binder numeric; soft: typical band (e.g. 200–800 kg/m³). | §3 X1 | **Component sum rule:** Derived total from components; sanity (positive); optional typical band. |
| V37 | **Aggregate sum:** Fine + Coarse ≈ Total aggregate within tolerance (e.g. ≤ 75 kg/m³). | §3 X2 | **Sum consistency:** Part + part ≈ total within tolerance. |
| V38 | **w/b consistency:** Water / Binder_total ≈ w/b within tolerance (e.g. ≤ 0.05). | §3 X3 | **Ratio consistency:** Derived ratio matches reported ratio. |
| V39 | **Density order:** Fresh density ≥ Dry density > 0. | §3 X4 | **Physical ordering:** One column ≥ another with positivity. |
| V40 | **Age order (soft):** Strength test age ≥ migration test age (optional; domain-specific). | §3 X5 | **Temporal ordering (soft):** Optional order between age columns. |

## 13. Duplicate and conflict

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V41 | **Row key:** Key = (Reference, Mix ID, test timing, Test methodology). | §4 | **Key definition:** Explicit tuple that should uniquely identify a measurement. |
| V42 | **Duplicate:** Same key + same target value → flag duplicate (soft). | §4 D1 | **Duplicate detection:** Same key + same value = duplicate row. |
| V43 | **Conflict:** Same key + different target value beyond tolerance (e.g. ±5%) → hard fail. | §4 D2 | **Conflict detection:** Same key + different value = data conflict. |

## 14. Row and paper decision logic

| # | Constraint | Source | Generalizable pattern |
|---|------------|--------|------------------------|
| V44 | **Hard-fail flags** → REJECT ROW; list all hard flags explicitly. | §5 | **Hard/soft classification:** Every rule tagged hard or soft; hard → reject. |
| V45 | **Soft flags only** → PASS_WITH_FLAGS. | §5 | **Soft-only → accept with flags.** |
| V46 | **No hard, no soft** → PASS. | §5 | **Clean row = PASS.** |
| V47 | **Paper-level:** Compute hard-fail rate, soft-flag rate, conflict rate, completeness on core set; optional EQI (0–100) with penalty formula. | §6 | **Aggregate metrics:** Per-paper rates and optional composite score. |
| V48 | **Output:** Per row: row_status, hard_flags[], soft_flags[]; per paper: accept/summary; never change data. | §7 | **Structured output:** Row status + flags; paper summary; read-only. |

---

# PART III — GENERALIZABLE RULES (REUSABLE PATTERNS)

Below are **generalizable rules** that can be reused for other test methods, schemas, or domains. Each is stated as a pattern with parameters.

## A. Extraction (master prompt)

| ID | Generalizable rule | Parameters | Example for another domain |
|----|--------------------|------------|----------------------------|
| G1 | **Single-source authority** | None | One prompt is the sole authority; no external assumptions. |
| G2 | **Method lock** | In-scope method name; list of excluded methods/proxies | “Only ASTM C1202”; exclude NT 492, diffusion, resistivity. |
| G3 | **Two-phase extraction** | Phase 1 output: eligibility, count, row list; Phase 2: schema fill only | Any test method: first freeze rows, then fill. |
| G4 | **Row contract (immutability)** | None | Row count and identities from Phase 1 are fixed in Phase 2. |
| G5 | **No inference in extraction** | None | No estimate, convert, back-calculate, or create rows for “expected” data. |
| G6 | **Eligibility: explicit method + numeric output** | Method name; “numeric” definition | Paper must name method and have ≥1 numeric in-scope value. |
| G7 | **Fail-fast rejection** | List: method not named; only other methods; only proxies; only modeled/converted; no numeric | Reject as soon as any condition holds. |
| G8 | **Valid output definition** | Accepted symbols/phrases; exclusion list for value types | “Only Dnssm”; exclude Da, Dapp, charge passed. |
| G9 | **1:1 row rule** | Target quantity definition | One row per reported instance of the quantity. |
| G10 | **No row inflation** | List of dimensions that must NOT multiply rows | Do not create one row per age, per replicate, etc. |
| G11 | **Row identity (minimum)** | Required: identifier, method, timing; optional: dimensions that differentiate value | Mix ID + method + age; optionally voltage, temp. |
| G12 | **Source hierarchy** | Tables > supplements > figures (with conditions) | Prefer tables; figures only if numeric and explicit. |
| G13 | **Deduplication** | Same value repeated → one row | Table cell repeated = one row. |
| G14 | **Schema-only fill** | Missing token (e.g. “N.A.”); no add/delete rows; no inference | Fill schema only; “N.A.” for missing; preserve row set. |
| G15 | **Literal extraction** | No computed ratios/values unless explicitly allowed | Record as reported; no w/b from water/binder unless allowed. |
| G16 | **Output purity** | Dataset only; no summaries or validation in extraction output | Return only the filled table. |

## B. Validation (validation prompt)

| ID | Generalizable rule | Parameters | Example for another domain |
|----|--------------------|------------|----------------------------|
| G17 | **Read-only validation** | None | Flags and status only; never add/delete/change rows or values. |
| G18 | **Scope lock (method filter)** | Method column name; allowed values/aliases | Evaluate only rows where method = “NT BUILD 492” or alias. |
| G19 | **Global type rule** | Per column: numeric (parseable or “N.A.”) or categorical (non-empty or “N.A.”) | Apply to all columns by type. |
| G20 | **Strict numeric format** | Disallowed: ranges, inequalities, approximate, uncertainty | Flag “18–20”, “>90”, “~30”, “30±2”. |
| G21 | **Required columns** | List of columns that must be non-empty | Reference, Mix ID, Test methodology. |
| G22 | **Categorical allowed set** | Column; list of allowed values (case-insensitive optional) | Strength type ∈ {Cube, Cylinder, N.A.}. |
| G23 | **Bounded numeric (hard + soft)** | Column; hard [min, max]; optional soft [min, max] | w/b: hard (0, 1.2]; soft typical ≤ 0.9. |
| G24 | **Non-negativity (mass/volume)** | List of columns | All kg/m³ columns ≥ 0. |
| G25 | **Soft plausibility bands** | Per-column typical range | Water 80–350, Cement 150–650, etc. |
| G26 | **Percent bounds** | Column; hard [0, 100] (or domain range) | Humidity, air content, NaCl %. |
| G27 | **Temperature bounds** | Column; hard range; optional soft typical | Curing: hard -5–80; soft 10–40. |
| G28 | **Structured field (parse + constraint)** | Column; parse rule; constraint on extracted component | Specimen: parse “Ø100×50”; thickness 30–100 mm. |
| G29 | **Target quantity rule** | Column; hard (e.g. > 0 or range); optional soft band | Migration coeff. > 0; soft 0.1–100. |
| G30 | **Composition bounds** | Per-oxide 0–100; per-binder sum ≤ 110 (or domain) | Oxide columns; sum of oxides. |
| G31 | **Indicator consistency** | If “reported” = Yes then numeric fields should be present (soft) | Chemistry reported vs oxides N.A. |
| G32 | **Component sum rule** | Sum(components) = total; hard > 0; optional soft band | Binder_total = cement + SCMs; 200–800. |
| G33 | **Sum consistency** | Part + part ≈ total within tolerance | Fine + Coarse ≈ Total aggregate. |
| G34 | **Ratio consistency** | Derived ratio ≈ reported ratio within tolerance | Water/Binder ≈ w/b. |
| G35 | **Physical ordering** | Col_A ≥ Col_B > 0 | Fresh density ≥ Dry density. |
| G36 | **Row key definition** | Key = (col1, col2, …) | Reference, Mix ID, age, method. |
| G37 | **Duplicate detection** | Same key + same value → soft flag | Same key + same Dnssm. |
| G38 | **Conflict detection** | Same key + different value beyond tolerance → hard | Same key; Dnssm differs > 5%. |
| G39 | **Hard/soft classification** | Each rule → hard (REJECT) or soft (PASS_WITH_FLAGS) | List hard flags; rest soft. |
| G40 | **Paper-level metrics** | Rates (hard fail, soft, conflict); completeness on core set; optional EQI formula | Per-paper summary; optional 0–100 score. |

---

# PART IV — SUMMARY TABLES

## Master prompt: constraint count by category

| Category | Count | Examples |
|----------|-------|----------|
| Meta / scope | 3 | Sole authority, method lock |
| Stage A role/boundaries | 3 | Two-phase, row contract, no inference |
| Eligibility/rejection | 5 | Fail-fast, explicit method, numeric required |
| Valid row definition | 5 | 1:1, no inflation, exclusions |
| Row identity | 3 | Required, conditional, never |
| Anti-duplication/sources | 3 | Tables authoritative, dedup, figures |
| Stage A output | 1 | Eligibility, count, row list |
| Stage B role/schema | 8 | Schema-only, literal, immutability, output purity |
| **Total** | **31** | |

## Validation prompt: constraint count by category

| Category | Count | Examples |
|----------|-------|----------|
| Role/scope | 2 | Read-only, method filter |
| Global typing | 3 | Numeric/categorical, disallowed formats |
| Identity/required | 3 | Reference, Mix ID, method |
| Categorical allowed | 5 | Cement type, RA, strength type, etc. |
| Ratio/dimensionless | 3 | w/b, cube-cyl, VFA |
| kg/m³ | 2 | Non-negativity, soft bands |
| Temperatures/workability | 6 | Curing, humidity, specimen T, air, flow, slump |
| Ages/strength/specimen | 5 | Ages, strength, migration age, size, N |
| Solutions | 3 | NaCl, NaOH, AgNO3 |
| Target quantity | 1 | Dnssm |
| Oxide/chemistry | 3 | Per-oxide, sum, indicator |
| Cross-field | 5 | Binder total, aggregate sum, w/b, density, age |
| Duplicate/conflict | 3 | Key, duplicate, conflict |
| Row/paper decision | 5 | Hard/soft, PASS/REJECT, paper metrics, output |
| **Total** | **48** | |

## Generalizable rules: count by domain

| Domain | Count | IDs |
|--------|-------|-----|
| Extraction (master) | 16 | G1–G16 |
| Validation | 24 | G17–G40 |
| **Total** | **40** | |

---

This document stays in `paper/`. Use it to (1) document exactly what constraints you have in both prompts, (2) adapt the same structure to another test method or schema, or (3) describe in the paper a “generalizable rule set” for schema-driven extraction and validation.
