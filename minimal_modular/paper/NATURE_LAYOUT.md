# Nature / Nature Communications – What They Expect & Dedicated Layout

**Target:** Nature Communications (primary) or Nature (flagship, highest impact).  
This file summarizes **what Nature expects** and gives a **section layout and rules** tailored to both.

---

## 1. What Nature Communications Expects

### Editorial bar
- **High-quality original research** of interest to that specific research community.
- **Important advances** within a discipline; may not need the broader scientific reach of the flagship *Nature*.
- No pre-submission enquiries; submit full manuscript.

### Required section order (strict)
1. **Title**
2. **Abstract**
3. **Introduction**
4. **Results**
5. **Discussion** (optional)
6. **Methods** (optional)
7. **Data availability**
8. **Code availability** (if applicable)
9. **References**
10. **Acknowledgements** (optional)
11. **Author contributions**
12. **Competing interests**

**Critical:** **Results come before Methods.** Introduction → Results → Discussion → Methods.

### Word and length limits
| Element | Limit |
|--------|--------|
| **Title** | Max **15 words**; no punctuation or puns |
| **Abstract** | Max **200 words** (some guides say 150); no references, no abbreviations |
| **Main text** | Ideally ≤ **5,000 words** (excludes Abstract, Methods, References, figure legends) |
| **Methods** | Typically < **3,000 words** |
| **Figure legends** | Max **350 words** each |
| **References** | Guideline: do not exceed **70** |
| **Display items** | Up to **10** figures/tables combined; if main text <2,000 words, max **4** figures/tables |

### Abstract (Nature Communications)
- **Dual role:** General introduction to the topic + **non-technical** summary of main results and implications.
- **Start:** Background (2–3 sentences).
- **End:** Final sentence must start with **“Here we …”** or **“In this work we …”** (or similar) summarizing **major results and conclusions in present tense**.
- No references, acronyms, or abbreviations.

### Introduction
- **One section** headed “Introduction”; **no subheadings**.
- Referenced text expanding on background (overlap with abstract is OK).
- **Last paragraph:** Should preview results using **“In this work”** or **“Here we show”**.

### Results
- **Subheadings required**; divide by topic.
- Subheadings: max **60 characters**; **no numbering**, no secondary (nested) subheadings.

### Discussion
- **Succinct**; **no subheadings**.

### Methods
- **Subheadings** for reproducibility.
- Place **after** Discussion.

### Back matter (required/optional)
- **Data availability** – required.
- **Code availability** – if applicable.
- **Author contributions** – required.
- **Competing interests** – required.

---

## 2. What Nature (Flagship) Expects (Higher Bar)

### Editorial bar
- **Substantial advance** in the field; conclusions must represent a **major step**.
- Broader **scientific significance** and reach than Nature Communications.
- Very selective; many submissions are transferred to Nature Communications or other journals.

### Structure
- **Summary paragraph** (not “Abstract”): max **200 words**, fully referenced; separate from main text.
  - 2–3 sentences introducing the field at a basic level.
  - Background and rationale.
  - Main conclusions using **“Here we show”**.
  - 2–3 sentences on broader context.
  - Avoid numbers, abbreviations, acronyms unless essential.
- **Main text:** Short; subheadings up to **40 characters**.
- **Length:** ~2,500 words (6 pages) to ~4,300 words (8 pages) depending on discipline; **typically ≤50 references** (more in Methods/Supplementary allowed).

### Practical note
- Same **section logic** (Introduction → Results → Discussion → Methods) can be used; Nature uses a **summary** instead of a standard abstract and is stricter on novelty and impact.

---

## 3. Dedicated Layout for Nature Communications (Strict Order)

Use this as the **master layout** when drafting for Nature Communications.

```
1. TITLE
   (max 15 words; no punctuation or puns)

2. ABSTRACT
   (max 200 words; no refs, no abbreviations)
   – Background (2–3 sentences)
   – End with: “Here we …” or “In this work we …” (major results, present tense)

3. INTRODUCTION
   (no subheadings; referenced; final paragraph: “In this work” / “Here we show”)

4. RESULTS
   (subheaded; max 60 chars per subheading; no numbering)
   4.1 [Subheading 1 – e.g. Pipeline and case study setup]
   4.2 [Subheading 2 – e.g. Extraction and validation performance]
   4.3 [Subheading 3 – e.g. Source-level outcomes and limitations]

5. DISCUSSION
   (succinct; no subheadings)

6. METHODS
   (subheaded; typically <3,000 words)
   6.1 Overview of the pipeline
   6.2 Document processing and input
   6.3 Schema definition
   6.4 Prompt design and extraction
   6.5 Validation
   6.6 Caching and reproducibility

7. DATA AVAILABILITY

8. CODE AVAILABILITY
   (if applicable)

9. REFERENCES
   (guideline: ≤70)

10. ACKNOWLEDGEMENTS
    (optional)

11. AUTHOR CONTRIBUTIONS

12. COMPETING INTERESTS
```

---

## 4. Detailed Section Map (Nature Communications)

### 2. Abstract (~150–200 words)
- **Sentences 1–2:** Background – structured durability data needed; manual extraction doesn’t scale.
- **Sentences 3–4:** Gap – lack of reliable, validated extraction for civil/durability.
- **Sentences 5–6:** Approach – schema + instructions → PDFs → OCR → LLM → validation + grounding.
- **Sentences 7–8:** Results – case study (NT BUILD 492); [X] refs, [Y] processed; pass rate, grounding; limitations in brief.
- **Final sentence:** Must start **“Here we show …”** or **“In this work we …”** (e.g. “In this work we show that a schema-driven pipeline with prompt-guided validation yields reliable extraction of chloride migration data from literature, enabling systematic synthesis for durability and sustainability applications.”).

### 3. Introduction (no subheadings)
- **Para 1:** Problem (unstructured literature; manual extraction).
- **Para 2:** Domain and need (durability, LCA, service-life, ML).
- **Para 3:** Prior work (rule-based; LLM-based extraction); gap (civil/durability + validation + grounding).
- **Para 4:** “In this work we present …” / “Here we show …” – pipeline and scope (PDF module).
- **Para 5:** Goal and case study (NT BUILD 492); preview of main results.

### 4. Results (subheaded; no numbering; ≤60 chars per subheading)
- **4.1** e.g. *Pipeline and case study setup* – Figure 1; NT BUILD 492 dataset, schema, LLM(s).
- **4.2** e.g. *Extraction and validation performance* – Table 1 (per-source), Table 2 (aggregate); pass rate, grounding.
- **4.3** e.g. *Source-level outcomes and limitations* – Examples; the five problematic cases; causes and implications.

### 5. Discussion (no subheadings)
- Strengths; comparison with prior work; transferability; limitations; future work.

### 6. Methods (subheaded)
- 6.1 Overview of the pipeline  
- 6.2 Document processing and input  
- 6.3 Schema definition  
- 6.4 Prompt design and extraction  
- 6.5 Validation  
- 6.6 Caching and reproducibility  

### 7–12. Back matter
- Data availability; Code availability (if any); References; Acknowledgements; Author contributions; Competing interests.

---

## 5. Figures and Tables (Nature Communications)

| Item | Placement | Notes |
|------|-----------|--------|
| **Figure 1** | Results §4.1 (or Methods §6.1 if you prefer) | Pipeline overview; legend ≤350 words |
| **Table 1** | Results §4.2 | Per-source outcome |
| **Table 2** | Results §4.2 | Aggregate metrics |
| **Table 3** (optional) | Results §4.2 | Per-rule/entity if needed |

- Total display items: **commensurate with length**; up to **10** (figures + tables); if main text <2,000 words, max **4**.

---

## 6. Checklist Before Submission (Nature Communications)

- [ ] Title ≤15 words, no punctuation/puns
- [ ] Abstract ≤200 words; ends with “Here we …” or “In this work we …”
- [ ] Section order: Introduction → **Results** → Discussion → **Methods**
- [ ] Introduction: no subheadings; last paragraph previews results
- [ ] Results: subheadings ≤60 characters; no numbering
- [ ] Discussion: no subheadings; succinct
- [ ] Methods: subheaded; <3,000 words typical
- [ ] Main text (excl. Abstract, Methods, Refs, legends) ideally ≤5,000 words
- [ ] Figure legends ≤350 words each
- [ ] References ≤70 (guideline)
- [ ] Data availability statement
- [ ] Author contributions; Competing interests

---

## 7. If You Target Nature (Flagship) Instead

- Replace standard abstract with a **referenced summary paragraph** (max 200 words) as above.
- Shorten and sharpen main text; emphasize **substantial advance** and **broad significance**.
- Keep the same narrative flow (Introduction → Results → Discussion → Methods); subheadings ≤40 characters.
- Expect higher bar on novelty and impact; transfer to Nature Communications is common.

---

*Use this layout for Nature Communications first; adjust for Nature if you later aim for the flagship.*
