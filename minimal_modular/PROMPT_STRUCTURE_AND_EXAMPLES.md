# How to structure prompts for CreteXtract

CreteXtract expects **two text prompts** from you (plus a **schema** Excel file). This guide shows the expected structure and gives copy-pasteable examples.

---

## 1. What CreteXtract expects

| Input | Format | Purpose |
|-------|--------|---------|
| **Schema** | Excel file, first row = column names | Defines which fields to extract. Column names must match what you refer to in both prompts. |
| **Extraction prompt** | Plain text (e.g. `.txt`) | Tells the LLM: what is in scope, how to count rows, how to identify one row, and how to fill the schema. This is the **master** / **initial** prompt. |
| **Validation prompt** | Plain text (e.g. `.txt`) | Short natural-language rules (e.g. "water between 100 and 300 kg/m³"). The pipeline compiles these into executable validation rules. Optional. |

The pipeline **injects** your prompts into a larger template: it adds the schema (field names + descriptions), then your instructions, then the PDF text. So you only write the **instructions** part; the system adds the rest.

**Row-count phase (optional):** If you enable row-count gating, the pipeline sends your extraction prompt (or a part of it) to the LLM to get an expected row count and row descriptions. It looks for a section in your prompt that mentions "counting rule", "row count", or "number of rows"; if missing, it uses a slice of your prompt (e.g. around "mix design", "age", etc.) as context for counting.

---

## 2. Extraction prompt — structure and example

### 2.1 What the extraction prompt must contain

Your extraction prompt is inserted under **"Here are your extraction instructions:"** in the full prompt. It should clearly state:

1. **Scope / method lock** — What exactly is in scope (e.g. NT BUILD 492 only) and what is out of scope.
2. **Row definition** — What counts as **one row** (e.g. one row per reported migration coefficient).
3. **Missing values** — What to output when a value is not in the paper (e.g. `"Missing"` or `"N.A."`).
4. **Literal extraction** — Extract only what is explicitly stated; do not infer or invent.
5. **(Optional) Counting rules** — If you use row-count gating, a short "Counting rule" or "Row count" section helps the row-count phase.

Use **exact schema field names** when you refer to columns (e.g. `migration_coefficient`, `w_b_ratio`). The pipeline will show the LLM the schema right above your instructions.

### 2.2 Example: NT BUILD 492 extraction prompt

Save this as a `.txt` file and upload it as the **extraction prompt** (or point the CLI to it with `--instructions`).

```
SCOPE AND METHOD LOCK
- Extract data ONLY from papers that explicitly report results according to NT BUILD 492 (non-steady-state chloride migration).
- One row = one reported migration coefficient (D_nssm) value from NT BUILD 492.
- Do NOT extract: diffusion coefficients, RCPT, other test methods, back-calculated values, or proxy metrics.
- If the paper does not name NT BUILD 492 or does not report numeric migration coefficients, reject the paper (no rows).

ROW DEFINITION
- Each row corresponds to exactly one numeric NT BUILD 492 migration coefficient reported in tables or figures.
- Do not create multiple rows for the same value (e.g. do not duplicate rows per replicate or per age unless each age has a distinct reported coefficient).
- Count rows from tables first; if values appear only in figures, one row per explicit numeric value.

MISSING VALUES AND LITERAL EXTRACTION
- Use "Missing" for any schema field that is not explicitly stated in the paper.
- Do NOT infer, estimate, or compute values (e.g. do not calculate w/b from water and cement unless the paper gives it).
- Record numbers exactly as reported; use the units specified in the schema (e.g. migration coefficient in 10^-12 m²/s).

SCHEMA DISCIPLINE
- Populate every schema field for every row. Use "Missing" for absent values.
- Do not add or remove columns. Use the exact field names from the schema.

Counting rule / Row count (for pre-analysis):
- Count how many distinct NT BUILD 492 migration coefficient values are reported (one per mix/age/condition combination when each has a reported value).
- Tables are authoritative; repeated values count as one row.
```

You can shorten or extend this; the important parts are: **scope**, **one row = …**, **Missing**, **literal only**, and optionally **Counting rule**.

---

## 3. Validation prompt — structure and example

### 3.1 What the validation prompt is used for

The **validation prompt** is a short natural-language description of quality rules. The pipeline sends it to an LLM together with your **schema column names**; the LLM returns a **validation config** (JSON) with rules like:

- `water between 100 and 300` → `pd.to_numeric(df['water'], errors='coerce').between(100, 300)`
- `migration coefficient must be positive` → `pd.to_numeric(df['migration_coefficient'], errors='coerce') > 0`

Column names in your validation prompt should match your **schema** (after normalization: spaces and case can be normalized by the pipeline). The pipeline uses **exact** or **fuzzy** column matching when applying rules.

### 3.2 What to write (natural language)

- One rule per line or a short paragraph.
- Refer to columns by name (as in the schema).
- Use ranges and conditions: "X between A and B", "Y must be positive", "Z required non-empty".
- You can say "error" vs "warning" if you want (the LLM may map these to severity).

### 3.3 Example: NT BUILD 492 validation prompt

Save this as a `.txt` file and upload it as the **validation prompt**.

```
- water: between 100 and 300 kg/m³ (numeric).
- cement: between 150 and 600 kg/m³ (numeric).
- w_b_ratio: between 0.3 and 0.8 (numeric).
- migration_coefficient: must be positive (numeric, in 10^-12 m²/s).
- curing_age: non-negative (numeric, days).
- reference: required, non-empty (no "Missing" for reference).
- mix_id: required, non-empty (no "Missing" for mix_id).
- No duplicate mix_id per source (paper-level check).
```

The pipeline will convert this into a JSON config with one rule per constraint and will run these rules on the extracted table. Numeric comparisons use `pd.to_numeric(..., errors='coerce')` so that non-numeric cells are treated as failing the check.

---

## 4. How the full prompt looks (for extraction)

You don’t write this — the pipeline builds it. For reference, the **structure** is:

1. **Schema block** — "Here is the schema you must populate:" + list of fields (name, type, description).
2. **Your extraction instructions** — The content of your extraction prompt file.
3. **Source content** — The PDF text (truncated to 200,000 characters).
4. **Output format** — "Return ONLY a JSON array of objects. Each object must contain ALL schema fields. Use 'Missing' for values not found."

When **row-count gating** is enabled, the pipeline adds before your instructions:

- **ROW COUNT CONSTRAINT** — "You MUST extract EXACTLY N rows."
- **Rows to extract** — Optional short descriptions (Row 1: Mix A, 28 d; Row 2: Mix B, 28 d; …).
- **CRITICAL RULES** — No more, no fewer than N rows; use "Missing" when not found; do not skip or add rows.

So your extraction prompt is always the **middle** part: the authority on scope, row definition, and how to fill the schema.

---

## 5. Schema (Excel) — reminder

- First row = header with **column names**.
- These names must match what you use in the extraction and validation prompts (e.g. `migration_coefficient`, `w_b_ratio`, `reference`, `mix_id`).
- The pipeline can optionally call an LLM to add short **descriptions** per column; otherwise it uses the headers as-is.

---

## 6. Quick checklist

| Item | Check |
|------|--------|
| Extraction prompt | Defines scope, "one row = …", Missing token, literal extraction; optional "Counting rule" for row-count phase. |
| Validation prompt | Short natural-language rules; column names match schema; ranges and conditions (e.g. "X between A and B"). |
| Schema (Excel) | First row = column names; names match prompts. |
| File format | Both prompts: plain text (e.g. `.txt`). Schema: Excel (`.xlsx`). |

For more detail on *what* to put in the master and validation prompts (eligibility, row identity, validation scope), see `paper/PROMPT_ENGINEERING_WHAT_TO_PROVIDE.md`. For running the pipeline, see `README.md` and `QUICKSTART_VALIDATION.md`.
