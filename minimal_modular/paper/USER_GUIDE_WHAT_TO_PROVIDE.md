# What the User Is Expected to Provide — High-Level Guide

Based on the **Master Instruction prompt** and **Validation logic prompt** used for the NT BUILD 492 migration case study. This describes what to include in each input for the best results. No code changes; doc only in `paper/`.

---

## 1. Master instruction prompt (extraction)

**Role:** Tells the system *what* to extract, *how* to decide eligibility*,* and *how* to count and fill rows. It is the single authority for acceptance/rejection, row identification, row count, and schema-based data population.

### What to include for best results

**A) Purpose and scope**
- State clearly: this prompt is the sole authority for eligibility, row identification, row counting, and schema population.
- Define the **mechanism lock**: which test method or quantity is in scope (e.g. “only NT BUILD 492”; no other tests, no proxies, no back-calculation).
- List what is **out of scope** (e.g. diffusion tests, RCPT, resistivity, inferred values).

**B) Stage A — Eligibility and row identification (before any schema filling)**
- **Eligibility rules:** When to ACCEPT vs REJECT the paper (e.g. “NT BUILD 492 explicitly named and numeric results reported”).
- **Fail-fast rejection rules:** Conditions that immediately reject (e.g. only diffusion reported, only RCPT, only proxies, no numeric migration output).
- **Definition of “one valid row”:** What counts as a single extractable output (e.g. one row per explicitly reported NT BUILD 492 migration coefficient).
- **Row identity:** What defines a row (e.g. Mix ID, test method, migration test age; optionally voltage, temperature, solution).
- **Anti-duplication:** Tables are authoritative; repeated values → one row; how to treat figure-only values.
- **Stage A output:** Eligibility (ACCEPT/REJECT), method confirmation, row count N, and a frozen row list with identities and source location.

**C) Stage B — Schema-based data population**
- **Role:** Fill the user-provided schema only; do not add/delete/merge rows or change row identity.
- **Schema discipline:** Use exact schema field names and order; every field numeric or “N.A.”; no extra fields.
- **Data rules:** Record values exactly as reported; means only if stated; no inferred or computed values unless explicitly allowed.
- **Sources:** Prefer tables; use supplements if referenced; figure-digitized values only if numeric, with source noted.
- **Output:** Completed schema-filled dataset, all rows preserved, all fields filled, schema order and types respected.

**Summary for the user:**  
The master prompt should define (1) what is in/out of scope, (2) how to decide if a paper is eligible, (3) how to identify and count rows, (4) how to fill the schema without inventing or changing rows. Be explicit and mandatory; avoid external assumptions.

---

## 2. Validation logic prompt (quality rules)

**Role:** Describes how to *evaluate* the extracted data only. It does **not** add, delete, or modify rows or values; it only flags, row status, and paper-level metrics.

### What to include for best results

**A) Scope lock**
- Which rows are evaluated (e.g. only rows where test methodology is NT BUILD 492). Rows that don’t match → e.g. ROW_SKIPPED_WRONG_METHOD.

**B) Global typing rule**
- For numeric columns: value must be parseable as float or “N.A.”.
- For text/categorical: non-empty string or “N.A.”.
- Disallowed formats to flag (e.g. “18–20”, “>90”, “~30”, “30±2”).

**C) Column-level validation rules**
- **Identity/categorical:** Required non-empty (Reference, Mix ID); allowed values for cement type, test type, methodology, etc.
- **Ratios/dimensionless:** Allowed range (e.g. w/b in (0, 1.2]); soft bands if needed.
- **kg/m³ columns:** Non-negativity; optional soft plausibility bands (e.g. water 80–350, cement 150–650).
- **Temperatures, humidity, workability:** Hard bounds (e.g. curing temp −5 to 80 °C); optional soft typical ranges.
- **Ages, strength, specimen:** Hard bounds (e.g. age ≥ 0, strength 0–200 MPa, specimen thickness 30–100 mm).
- **Test solutions:** Ranges for NaCl %, NaOH M, AgNO3 M if present.
- **Migration output:** Hard (e.g. Dnssm > 0); optional soft typical range.
- **Oxide chemistry:** Per-oxide bounds (0–100); per-binder sum check (e.g. SiO2+CaO+Fe2O3+Al2O3+MgO ≤ 110).

**D) Cross-field consistency (“physics glue”)**
- Binder total = sum of cement + SCMs; sanity check (e.g. > 0, optional soft band 200–800 kg/m³).
- Aggregate sum vs total aggregate (e.g. |Fine + Coarse − Total| ≤ tolerance).
- w/b consistency: |Water/Binder_total − w/b| ≤ tolerance.
- Density ordering: Fresh ≥ Dry > 0.
- Optional: strength age vs migration age.

**E) Duplicate and conflict rules**
- Row key definition (e.g. Reference, Mix ID, migration age, test methodology).
- Duplicate: same key and same value → flag.
- Conflict: same key, different value beyond tolerance → flag.

**F) Row decision logic**
- List which flags are **hard** (REJECT ROW) vs **soft** (PASS_WITH_FLAGS).
- Define outcomes: REJECT, PASS_WITH_FLAGS, PASS.

**G) Paper-level scoring (optional)**
- Per-paper: hard-fail rate, soft-flag rate, conflict rate, completeness on a core set of columns.
- Optional EQI (0–100) with clear penalty rules.

**H) Output requirements**
- Per row: row_status, hard_flags[], soft_flags[].
- Per paper: accept/reject or summary rates; never change the data.

**Summary for the user:**  
The validation prompt should define (1) which rows are in scope, (2) typing and column-level rules (ranges, formats), (3) cross-field consistency checks, (4) duplicate/conflict rules, (5) hard vs soft flags and row decision, (6) optional paper-level metrics. Everything is “flag only”; no editing of rows or values.

---

## 3. Schema (Excel)

**Role:** Defines the target columns and their order. The master prompt fills it; the validation prompt refers to the same column names.

### What to provide for best results

- **One header row:** Column names that will be used exactly in extraction and in validation (e.g. Reference, Mix_ID, Water_Binder_Ratio, Water_Content_kg_m3, Cement_Type_EN, Dnssm_10e_12_m2_s, …).
- **Column set aligned with the domain:** Include identity (Reference, Mix ID), mix design (water, cement, SCMs, aggregates in kg/m³), test conditions (ages, temperatures, solutions), and the target output (e.g. migration coefficient).
- **Consistency with both prompts:** The same names should appear in the master prompt (Stage B “schema field names”) and in the validation logic (column-level and cross-field rules). The pipeline infers canonical names from the schema; validation rules are matched to these columns (exact or fuzzy).

**Summary for the user:**  
Provide an Excel file whose first row lists all target columns. Match these names in the master prompt (so the LLM fills the right fields) and in the validation prompt (so rules apply to the right columns). No need to name the file in the paper—describe it as “an Excel schema defining the target columns.”

---

## 4. Quick reference table

| Input | User provides | Purpose |
|-------|----------------|---------|
| **Master instruction prompt** | Scope (which method/quantity); eligibility and rejection rules; definition of one row; row identity; rule to fill schema only; “N.A.” for missing; no inference. | So extraction is consistent, row count is correct, and only in-scope data is extracted. |
| **Validation logic prompt** | Scope of rows to evaluate; typing rules; column-level ranges and formats; cross-field consistency; duplicate/conflict rules; hard vs soft flags; row and paper outcomes. | So quality is checked without changing data; flags guide manual review. |
| **Schema (Excel)** | One header row with column names matching the domain and both prompts. | So the pipeline knows which fields to extract and which to validate. |

---

This guide is derived only from the content of the Master Instruction prompt and the Validation logic prompt you use for the NT BUILD 492 migration case study. Use it to explain to users (or in the paper’s Methods / Supplementary) what is expected in each input for best results.
