# Prompt Engineering for CreteXtract: What to Provide for Your Own Task

This document is based **only** on what exists in our **master (initial) prompt**, **validation prompt**, and **schema**. Nothing is invented. It answers: *If someone wants to use CreteXtract for their own specific task, what information do they need to provide?*

---

## What we have (and what you need to provide)

CreteXtract expects **three inputs** from the user:

1. **Schema** (Excel) — column definitions.
2. **Master (initial) prompt** — extraction logic: eligibility, row identification, row count, schema population.
3. **Validation prompt** — quality rules: what to check, and how to flag or accept/reject rows.

Below, each section is **directly derived** from what is written in our prompts. The left column describes what we have; the right column states what you need to provide for your own task.

---

## 1. Schema (Excel)

**What we have:**  
An Excel file whose first row is the list of column names. The pipeline uses these names for extraction (Stage B) and for validation. Column names in the master prompt and validation prompt refer to this same list.

**What you need to provide:**

- An Excel file with **one header row** containing the exact column names you want extracted and validated.
- Column names must **match** what you will refer to in both your master prompt and your validation prompt (same spelling and intent).
- No need to name the file in the paper or manual — just “the schema” or “the Excel schema.”

---

## 2. Master (initial) prompt — what we have and what you provide

Everything below is taken from the structure and content of our master prompt file.

### 2.1 Purpose and scope (what we have)

- The document states it is the **sole authority** for: acceptance/rejection of papers, row identification and row counting, row identity definition, schema-based data population.
- All rules are **mandatory**; **no external assumptions** allowed.

**What you need to provide:**  
In your master prompt, state clearly that this document is the single authority for eligibility, row identification, row count, and schema population, and that all rules are mandatory with no external assumptions.

---

### 2.2 Mechanism lock (what we have)

- Only **one** test method (or one “thing” being extracted) is in scope — here: NT BUILD 492.
- Explicit list of what is **not** in scope: other tests (e.g. diffusion, RCPT, other standards), back-calculation, equivalence claims.

**What you need to provide:**  
In your master prompt, define the **one** method or quantity in scope and list what is **out of scope** (other methods, proxies, derived values).

---

### 2.3 Two stages (what we have)

- **Stage A:** Eligibility, row identification, and row counting only. **No** schema fields are filled.
- **Stage B:** Schema-based data population only. Row count and row identity from Stage A are **immutable**.

**What you need to provide:**  
In your master prompt, define two stages: (1) eligibility + row identification + row count (no schema filling), (2) filling the schema only, without changing row count or row identity.

---

### 2.4 Stage A — Role and boundaries (what we have)

- Task is **strictly limited to:** determining eligibility, identifying which rows exist, computing row count, defining row identities.
- **Not allowed in Stage A:** fill schema, validate ranges, convert units/parameters, infer/estimate/compute, create rows for “expected but unreported” data, use proxies.

**What you need to provide:**  
In your master prompt, state exactly what the model is allowed to do in Stage A (eligibility + rows only) and explicitly list what it must **not** do (no filling, no validation, no inference, no conversion).

---

### 2.5 Stage A — Fail-fast rejection (what we have)

- Reject the paper **immediately** if: the in-scope method is not explicitly named; only other test types are reported; only proxy/indirect indicators are reported; the target quantity is only modeled/inferred/converted; or the method is mentioned but there is **no numeric** target output.

**What you need to provide:**  
In your master prompt, list the conditions under which the paper is **rejected** (e.g. method not named, only other methods, only proxies, no numeric output). These are your fail-fast rejection rules.

---

### 2.6 Stage A — Definition of a valid row (what we have)

- A value counts as a valid output only if it is **numeric** and **explicitly linked** to the in-scope method.
- **Accepted symbols and phrases** are listed (e.g. Dnssm, “chloride migration coefficient (NT BUILD 492)”).
- **Explicit exclusions:** never create rows for other quantities (e.g. diffusion coeff., charge passed), back-calculated values, qualitative rankings, proxy metrics.
- **Row count rule:** exactly **one row per** explicitly reported in-scope output.
- **Do not multiply rows** based on other variables (e.g. strength ages, curing regimes, replicates) or on statements without a numeric target value.
- If no numeric in-scope value exists, no row exists.

**What you need to provide:**  
In your master prompt, define: (1) what counts as a **valid** output (numeric + explicit link to your method), (2) **accepted symbols or phrases**, (3) **exclusions** (what must never become a row), (4) the rule “one row per reported [your quantity]”, and (5) what must **not** be used to multiply rows.

---

### 2.7 Stage A — Row identity (what we have)

- Each row must include: RowID (1…N), mix (or specimen) identifier, test method, and **migration test timing** (age or duration).
- **Conditional** (only if they differentiate values): e.g. applied voltage, test temperature, solution concentration.
- **Must never** define rows by: e.g. diffusion ages, SCM chemistry, specimen geometry, replicate count.

**What you need to provide:**  
In your master prompt, define: (1) **required** row-identity components (e.g. ID, mix/specimen, method, timing), (2) **optional** components that only matter when they change the value, and (3) what must **never** be used to define rows.

---

### 2.8 Stage A — Anti-duplication and sources (what we have)

- **Tables are authoritative.**
- **Repeated values → one row only.**
- **Figure-only values:** create rows only if numeric and explicit.

**What you need to provide:**  
In your master prompt, state: (1) which source is authoritative (e.g. tables), (2) that repeated values yield one row only, and (3) under what conditions figure-only values are allowed (e.g. numeric and explicit).

---

### 2.9 Stage A — Output (what we have)

- Stage A must produce **only:** (A) Eligibility (ACCEPT or REJECT + reason if REJECT), (B) Method confirmation, (C) Row count N, (D) Frozen row list (row identity descriptors and source location).

**What you need to provide:**  
In your master prompt, specify the **exact output** of Stage A: eligibility, method, row count, and the frozen list of rows (identities + source).

---

### 2.10 Stage B — Schema population (what we have)

- **Role:** Map information into the **user-provided schema**; fill **every** schema field for every row; use **“N.A.”** when a value is not explicitly reported; preserve units, data types, and semantics.
- **Not allowed:** create/delete/merge/split rows; modify row identity; infer/estimate/compute/convert; perform validation.
- **Schema-lock:** Use exact schema field names and order; do not add, remove, or rename fields; every field is numeric or “N.A.”; numeric fields contain numbers only.
- **Mechanism consistency:** In-scope fields only; out-of-scope fields (e.g. other test) get “N.A.” unless in schema.
- **Data extraction:** Record values exactly as reported; means only if stated; no computed ratios unless explicitly allowed.
- **Sources:** Prefer tables; use supplements if referenced; figure-digitized only if numeric, with source in Notes.
- **Row immutability:** Fill row by row; missing → “N.A.”; never drop or add rows.
- **Output:** Only the completed schema-filled dataset; no summaries, no validation, no commentary.

**What you need to provide:**  
In your master prompt, state: (1) that Stage B only **fills** the schema (no structural changes), (2) the **missing token** (e.g. “N.A.”), (3) **schema discipline** (exact names and order, types), (4) **literal extraction** (as reported; no inference unless allowed), (5) **source preference** (tables > supplements > figures with conditions), and (6) that the **output** is only the filled dataset.

---

## 3. Validation prompt — what we have and what you provide

Everything below is taken from the structure and content of our validation prompt file.

### 3.1 Role of validation (what we have)

- Validation **does not:** add/delete rows, modify values, infer missing values.
- Validation **only:** flags, row status, paper metrics.

**What you need to provide:**  
In your validation prompt, state that validation **only** evaluates and flags (and optionally paper-level metrics); it never changes the data.

---

### 3.2 Scope lock (what we have)

- Evaluate **only** rows where a specified column (e.g. Test methodology) indicates the in-scope method (exact or alias match).
- Rows that do not match → e.g. ROW_SKIPPED_WRONG_METHOD.

**What you need to provide:**  
In your validation prompt, define **which rows** are evaluated (e.g. by a method column and allowed values/aliases) and what happens to rows that do not match (e.g. skipped).

---

### 3.3 Global typing (what we have)

- **Numeric columns:** value must be parseable as float OR “N.A.”.
- **Text/categorical columns:** non-empty string OR “N.A.”.
- **Disallowed numeric formats:** e.g. “18–20”, “>90”, “~30”, “30±2” — flagged as non-parseable.

**What you need to provide:**  
In your validation prompt, define: (1) for numeric columns: parseable number or “N.A.”, (2) for categorical: non-empty or “N.A.”, and (3) which formats are **disallowed** (e.g. ranges, inequalities) and should be flagged.

---

### 3.4 Required and identity columns (what we have)

- **Reference:** required non-empty (not “N.A.”); hard fail if missing.
- **Mix ID:** required non-empty; hard fail if missing.
- **Test methodology:** must include the in-scope method; hard fail if wrong/missing.

**What you need to provide:**  
In your validation prompt, list which columns are **required** (must be non-empty) and which column must assert the **correct method**, and state that missing/wrong is a hard fail.

---

### 3.5 Categorical columns — allowed values (what we have)

- For each categorical column, the prompt lists **allowed values** (e.g. Cement type: string or “N.A.” with optional format hint; Compressive strength type: Cube, Cylinder, N.A.; Chemical composition: Yes/No, Reported/Not reported, N.A.).
- Some columns accept **either** categorical or numeric (e.g. Recycled aggregates: Yes/No/0/1 OR numeric % in [0,100]).

**What you need to provide:**  
In your validation prompt, for each categorical column, list the **allowed values** (or allowed formats if dual-format). Optionally specify hard vs soft when the value is missing or invalid.

---

### 3.6 Numeric columns — ranges (what we have)

- For each numeric column (or group), the prompt specifies: **hard** bounds (must hold) and optionally **soft** bounds (typical/plausible band; flag if outside).
- Examples: w/b hard (0, 1.2], soft if > 0.9; kg/m³ columns non-negative (hard), then per-column soft bands; temperatures, humidity, air %, flow, slump with hard (and sometimes soft) ranges; ages ≥ 0; strength range; specimen thickness range; solution concentrations; target quantity (e.g. Dnssm > 0 with soft band); oxide columns 0–100; per-binder oxide sum ≤ 110.

**What you need to provide:**  
In your validation prompt, for each numeric column (or group), define: (1) **hard** range or condition (must hold), and (2) if you use them, **soft** (typical/plausibility) bands and when to flag.

---

### 3.7 Cross-field consistency (what we have)

- **Binder total:** Binder_total = sum(cement + SCMs); hard: > 0 if any binder numeric; soft: e.g. 200–800 kg/m³.
- **Aggregate sum:** Fine + Coarse ≈ Total aggregate within a tolerance (e.g. 75 kg/m³).
- **w/b consistency:** Water / Binder_total ≈ reported w/b within tolerance (e.g. 0.05).
- **Density order:** Fresh density ≥ Dry density > 0.
- **Age order (soft):** Optional check (e.g. strength test age ≥ migration test age).

**What you need to provide:**  
In your validation prompt, define any **cross-field** rules you need: e.g. component sum = total, sum consistency within tolerance, derived ratio vs reported ratio, ordering between columns. State which are hard and which are soft.

---

### 3.8 Duplicate and conflict (what we have)

- **Row key** is defined (e.g. Reference, Mix ID, Concrete age at migration test, Test methodology).
- **Duplicate:** same key and **same** target value → flag (e.g. soft).
- **Conflict:** same key and **different** target value beyond a tolerance (e.g. ±5%) → hard fail.

**What you need to provide:**  
In your validation prompt, define: (1) the **row key** (which columns identify a unique measurement), (2) the **target value** column for duplicate/conflict, (3) **duplicate** rule (same key + same value → flag), and (4) **conflict** rule (same key + different value beyond tolerance → hard fail).

---

### 3.9 Hard vs soft flags and row decision (what we have)

- Each rule is classified as **hard** (REJECT ROW) or **soft** (PASS_WITH_FLAGS).
- The prompt lists which flags are hard; the rest are soft.
- Row outcome: **REJECT** if any hard flag; **PASS_WITH_FLAGS** if only soft flags; **PASS** if no flags.

**What you need to provide:**  
In your validation prompt, for each rule (or rule group), state whether it is **hard** or **soft**, and define the **row decision**: e.g. any hard → REJECT; soft only → PASS_WITH_FLAGS; none → PASS.

---

### 3.10 Paper-level and output (what we have)

- **Paper-level:** Optional: compute per-paper hard-fail rate, soft-flag rate, conflict rate, and completeness on a core set of columns; optional EQI (0–100) with a penalty formula.
- **Output:** Per row: row_status, hard_flags[], soft_flags[]; per paper: accept or summary rates (and EQI if used). **Never change the data or the rows.**

**What you need to provide:**  
In your validation prompt, state: (1) what **per-paper** metrics you want (if any), (2) the **output format** (row status + flags; paper summary), and (3) that validation **never** modifies the data.

---

## 4. Summary: Steps for the user (prompt engineering)

Based **only** on what is in our master prompt, validation prompt, and schema, a user who wants to use CreteXtract for their own task needs to provide:

**Schema**

1. An Excel file with one header row: the list of column names that will be used in both prompts.

**Master (initial) prompt**

2. **Authority and scope:** This document is the sole authority; all rules mandatory; no external assumptions.  
3. **Mechanism lock:** The one method/quantity in scope; list of exclusions.  
4. **Two stages:** Stage A = eligibility + row identification + row count (no schema fill); Stage B = schema fill only (row count and identity fixed).  
5. **Stage A — boundaries:** What the model is allowed and not allowed to do in Stage A.  
6. **Stage A — fail-fast rejection:** Conditions that immediately reject the paper.  
7. **Stage A — valid row:** Definition of a valid output (numeric + explicit link); accepted symbols/phrases; exclusions; one row per reported value; what must not multiply rows.  
8. **Stage A — row identity:** Required components; optional components; what must never define rows.  
9. **Stage A — anti-duplication and sources:** Authoritative source; repeated value → one row; when figure-only is allowed.  
10. **Stage A — output:** Eligibility, method, row count, frozen row list.  
11. **Stage B:** Schema-only fill; missing token; schema discipline; literal extraction; source preference; output = dataset only.

**Validation prompt**

12. **Role:** Validation only flags and assigns status; never changes data.  
13. **Scope lock:** Which rows are evaluated (e.g. by method column and allowed values).  
14. **Global typing:** Numeric = parseable or “N.A.”; categorical = non-empty or “N.A.”; disallowed formats.  
15. **Required columns:** Which columns must be non-empty; method column check.  
16. **Categorical columns:** Allowed values (or formats) per column; hard/soft if missing or invalid.  
17. **Numeric columns:** Hard range (and optional soft band) per column or group.  
18. **Cross-field rules:** Component sums, sum consistency, ratio consistency, ordering; hard/soft.  
19. **Row key and duplicate/conflict:** Key definition; duplicate rule (same key + same value); conflict rule (same key + different value beyond tolerance).  
20. **Hard/soft and row decision:** Which rules are hard (REJECT) vs soft (PASS_WITH_FLAGS); row outcome.  
21. **Paper-level and output:** Per-paper metrics (optional); output format; never change data.

---

This is **prompt engineering** for CreteXtract: everything above is derived only from the content of our master prompt, validation prompt, and schema. No new rules were created.
