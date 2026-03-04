# Main manuscript vs appendix (Supplementary Information)

**Target:** Nature Communications — main text ≤ 8,000 words; total (main + refs) ≤ 12,000 words.  
**Principle:** Main = what a reader needs to understand the contribution, judge the method, and see the key results. Appendix/SI = full detail for reproducibility and for reviewers who want to dig deeper.

---

## 1. Keep in the main manuscript

### 1.1 All of these sections (no cuts)

| Section | Why in main |
|--------|-------------|
| **Abstract** | Required; only place many readers stop. |
| **Introduction** | Problem, gap, contribution, case study—core narrative. |
| **Methods — Overview** | Pipeline in one place; Fig 1. |
| **Methods — Document processing** | One short paragraph (Surya, cache). |
| **Methods — Schema definition** | Conceptual schema (what a row is, hierarchy). **One compact table** (Table 3) with field name, type, description, units—e.g. one line per field; no need for 20 columns. |
| **Methods — Prompt design** | Open vs constrained; row-count phase; chunking. Figs 4, 5. No full prompt text. |
| **Methods — LLM details** | One short paragraph: model(s), temperature, max tokens, grounding definition, rule-execution safety. |
| **Methods — Validation** | Natural language → rules; row/paper/column/dataset scope; **one small example table** (Table 5: 3–5 example rules). Fig 6. |
| **Methods — Datasets** | Corpus source (Razmi et al.), ground truth, selection criteria. Short. |
| **Methods — Evaluation criteria** | Definitions of row-count match, precision/recall, grounding, row-level accuracy; **one short paragraph** plus “tolerances reported in Results.” |
| **Methods — Caching** | One short paragraph: what is cached (Surya, LLM, schema) and that re-runs reproduce. |
| **Methods — Comparison baselines** | One short paragraph each (rule-based, BERT-NER); no implementation detail. |
| **Results — all subsections** | Setup, extraction performance, row-count gating, explainability, baseline comparison. **All result tables and figures stay in main** (Tables 1, 2, 4, 6, 7; Figs 7, 8, 9). This is the evidence. |
| **Discussion** | Strengths, limits, where LLMs fail vs where the mechanism helps, guarantees. Fig 2 (human-in-the-loop). |
| **Conclusion** | One short paragraph with headline numbers and release commitment. |
| **Data availability / Code availability** | Short statements; link or “upon publication.” |
| **References** | In main (≤70). |

### 1.2 Figures and tables in main (current plan)

- **Figures:** 1 (pipeline), 2 (human-in-the-loop), 3 (schema), 4 (open vs constrained), 5 (row-count phase), 6 (validation workflow), 7 (method comparison), 8 (explainability example), 9 (per-column performance). All stay in main at first citation.
- **Tables:** Table 1 (per-source summary—can be **summarized** if 50+ sources: “see Supplementary Table S1”), Table 2 (aggregate metrics), Table 3 (schema—compact), Table 4 (method comparison), Table 5 (validation examples—small), Table 6 (per-column metrics), Table 7 (error analysis). If word count forces a cut, first move **Table 1 full listing** to SI and keep a short summary in main.

---

## 2. Move to Supplementary Information (appendix)

Put the following in **Supplementary Information** (SI) so the main text stays under 8,000 words and stays focused.

| Content | Put in SI as | Main text keeps |
|---------|--------------|------------------|
| **Full schema table** | **Supplementary Table S1** — full NT BUILD 492 schema (all columns, types, descriptions, units, examples). | One short paragraph + compact Table 3 (e.g. 10–12 key fields only). |
| **Full per-source outcomes** | **Supplementary Table S2** — every source, expected/extracted rows, status, notes (when N is large). | Short summary sentence + “see Supplementary Table S2.” |
| **Extended validation examples** | **Supplementary Table S3** — full list of validation rules (natural language → generated expression) if you have many. | Table 5 with 3–5 representative examples only. |
| **Extraction prompt (full text)** | **Supplementary Note 1** or **Supplementary File** — complete NT BUILD 492 extraction prompt. | Methods: “The master prompt specifies scope (NT BUILD 492 only), row definition (one row per reported migration coefficient), missing-value token (‘Missing’), and literal extraction; see Supplementary Note 1.” |
| **Validation prompt (full text)** | **Supplementary Note 2** or **Supplementary File** — complete validation prompt. | Methods: “The validation prompt defines ranges and required fields in natural language; see Supplementary Note 2.” |
| **Caching and reproducibility (detail)** | **Supplementary Note 3** — cache keys, invalidation, seed handling, exact model version strings. | Main: one short paragraph (what is cached; re-runs reproduce). |
| **Baseline implementation details** | **Supplementary Note 4** — rule-based regex/patterns; BERT-NER architecture and training (if implemented). | Main: one short paragraph each; Table 4 comparison. |
| **Corpus / document list** | **Supplementary Table S4** or **Supplementary Data** — list of paper IDs or document identifiers in the corpus. | Main: “Corpus drawn from Razmi et al. (2025); document list in Supplementary Table S4.” |
| **Ablation or sensitivity** | **Supplementary Fig. S1, S2** and **Supplementary Table S5** — e.g. with/without gating, chunk-size sensitivity, multiple LLMs. | Main: one sentence + “see Supplementary Information.” |
| **Extra workflow diagrams** | **Supplementary Fig.** — e.g. column alignment flow, validation-config generation flow, if you have them. | Main: Figs 1–9 only. |
| **Evaluation tolerances (full)** | **Supplementary Note 5** — exact numeric tolerances (e.g. 1% relative, 0.01 absolute) and string normalization rules. | Main: “We report tolerances in Results; full definitions in Supplementary Note 5.” |

---

## 3. Summary checklist

| Item | Location |
|------|----------|
| Abstract, Introduction, Conclusion | Main only |
| Methods: overview, pipeline, schema (compact), prompts (concept only), validation (concept + 3–5 rule examples), datasets, evaluation criteria (definitions), caching (short), baselines (short) | Main |
| Results: all subsections, headline tables (2, 4, 6, 7), comparison figure (7), explainability (8), per-column (9) | Main |
| Table 1 (per-source): full listing if N large | SI; summary in main |
| Table 3: full schema if many columns | SI; compact table in main |
| Full extraction and validation prompt text | SI (Note or File) |
| Corpus document list | SI (Table or Data) |
| Detailed caching, baseline implementation, tolerances | SI (Notes) |
| Ablations, extra figures | SI |
| Data availability, Code availability, References | Main |

---

## 4. When to actually move something

- **Word count:** If main text exceeds 8,000 words after filling placeholders, trim Methods (e.g. shorten “Caching” and “Baselines”) and move full Table 1 and full schema to SI.
- **Reviewer request:** If a reviewer asks for “full prompt” or “full list of sources,” point to SI or add a short SI note with the file.
- **Reproducibility:** Data and code availability stay in main; actual **files** (prompts, schema, configs) can be hosted and linked from SI or from the repository.

Keeping the main manuscript to **one clear story** (gap → method → results → implications) with **essential methods and all key results** in the main text, and **full detail and listings** in SI, matches Nature Communications expectations and keeps the paper readable.
