# Contribution and Differentiator: What This Algorithm Offers That Others Have Not

**Purpose:** Spell out the distinctive strength of the method so the paper clearly shows its contribution and “the power nobody else has tried” in this domain.

---

## 1. The main differentiator: explainability + full visibility + human-in-the-loop

**What others typically do:** Extraction tools and LLM-based pipelines often output only a pass/fail, a score, or a table. When the row count is wrong or a source is rejected, the user gets a flag or a number—not the **reason why**.

**What our method does:** Everything is shown in the **front end**. When the algorithm does not extract the right number of rows (e.g. 8 instead of 28, or 18 instead of 28), the user does not only see “Row Mismatch.” The system provides:

- **Logic** — How the expected row count was derived (e.g. from which tables, equations, sample counts: migration 6×2, diffusion 4×2, binding 4×2).
- **Reasoning** — Why that structure was expected (which tables, experimental factors, test conditions).
- **Alternative candidates** — Other plausible interpretations (e.g. 28, 20, or 10 rows under different reading strategies).

So the user sees **why** the algorithm extracted a given number and can **act**: accept, correct, re-run, or refine the prompt. That is a **human-in-the-loop** process with full visibility, which adds **credibility** (outcomes are auditable, not black-box).

---

## 2. Why this is a contribution

- **No black box:** Rejections and mismatches come with an explanation, not only a flag or score.
- **Front-end exposure:** All logic, reasoning, and candidates are visible in the interface; the user is not left guessing.
- **Human-in-the-loop:** The user can validate, correct, or re-run with full information, which supports trust and quality assurance.
- **To our knowledge:** No prior approach in civil engineering or durability-focused PDF extraction offers this combination—schema- and prompt-driven extraction **plus** explicit, front-end-exposed logic and reasoning for every mismatch or rejection.

---

## 3. How to say it in the paper

- **Abstract:** Mention that when a source is rejected or shows a row-count mismatch, the system provides logic, reasoning, and alternative candidates in the front end, enabling a **human-in-the-loop** process and **auditable, credible** outcomes (not black-box pass/fail).
- **Results (§4.3):** State that all of this is exposed in the front end; when the algorithm extracts e.g. 8 instead of 28, the user sees the reason why; this supports a human-in-the-loop process and adds credibility.
- **Discussion (Strengths):** Emphasise explainability and human-in-the-loop; full visibility in the front end; user can see why a given count was extracted and can intervene; to our knowledge no prior work in this domain offers this combination.
- **Methods (§6.4):** Describe the row-count phase as outputting, per source, expected count, logic, reasoning, and alternative candidates, so that mismatches and rejections have an auditable explanation.

---

## 4. One-sentence pitch

**“When the algorithm extracts 8 rows instead of 28, the user sees the logic and reasoning behind it in the front end and can intervene—a human-in-the-loop, auditable process that, to our knowledge, no other durability-extraction approach offers.”**

Use this to reinforce the contribution wherever you need a short, sharp statement of what makes the method distinctive and credible.
