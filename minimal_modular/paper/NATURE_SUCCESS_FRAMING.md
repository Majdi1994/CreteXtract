# Nature Success: One Clear Contribution (Algorithm / Workflow / Method)

**Goal:** One consistent framing so the paper reads as a single, strong contribution and succeeds in Nature Communications.

---

## Recommendation: Lead with **"method"**, support with **"pipeline"** and **"algorithm"**

- **In Title, Abstract, Introduction, and first line of Results:** use **"method"** or **"pipeline"** as the main noun.  
  - Example: *"Here we present a **method** that…"* or *"We present a **pipeline** that…"*  
  - Nature often uses "method" in high-impact papers; "pipeline" is standard in data/ML and is accurate.

- **In Methods:** you can say the method **comprises a pipeline** or **an algorithm** (the sequence of steps: schema inference → PDF-to-text → row-count gating → extraction → normalization → validation). That satisfies readers who look for a clear "algorithm" or "workflow" without overclaiming a new core algorithm.

- **Use one lead term consistently** in the first impression (title, abstract, intro). Don’t mix "we present an algorithm" in the abstract and "our workflow" in the intro; pick one and repeat it.

---

## Suggested wording (copy-paste ready)

**Abstract (opening of “what we present”):**  
*"Here we present a **method** that takes a domain schema, extraction and validation prompts, and a corpus of PDFs, and returns structured, traceable datasets with row-level and source-level checks."*

**Introduction (paragraph 4):**  
*"In this work we present a **method** that takes a user-defined schema, a master extraction prompt, an optional validation prompt, and a set of PDFs, and produces structured datasets with validation at multiple levels. The **pipeline** performs PDF-to-text conversion via Surya (Datalab API), optional row-count estimation, LLM-based extraction with constrained prompts, and validation including rule-based checks and source grounding."*

**Methods (first sentence of 6.1):**  
*"The **method** consists of a **pipeline** with the following stages: schema inference, document conversion, optional row-count gating, extraction (with chunking when needed), normalization, and multi-level validation. The **algorithm** proceeds as follows: [then list the steps]."*

So: **method** = the contribution; **pipeline** = how it’s structured; **algorithm** = the step-by-step procedure in Methods. All three support the same story.

---

## Title options (≤15 words) — pick one and keep the rest of the paper aligned

1. *A method for extracting chloride migration data from literature for durability and sustainability*  
2. *Schema-driven extraction of chloride migration data from literature for durability and sustainability*  
3. *From unstructured literature to structured durability data: a pipeline for concrete durability*  

Use the same noun in the abstract and intro as in the title (e.g. if title says "method," abstract says "we present a method").

---

## Checklist for a strong, single message

- [ ] One main noun for your contribution in Title + Abstract + Intro: **method** or **pipeline**.  
- [ ] **Method** = the thing you contribute; **pipeline** = its structure; **algorithm** = the steps (fine in Methods).  
- [ ] Civil-engineering first: problem = durability data; your contribution = method/pipeline to get that data.  
- [ ] "Here we show" in Abstract and end of Intro.  
- [ ] Results = what you get when you run the method (N studies, rows, time, validation).  
- [ ] No code files changed; only `paper/` docs.

Using **method** as the lead term and **pipeline/algorithm** in Methods gives you a clear, Nature-friendly framing that stays accurate and doesn’t overclaim.
