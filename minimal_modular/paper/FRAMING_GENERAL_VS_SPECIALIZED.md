# Framing the Paper and Thesis: What Will Save the PhD?

You have two audiences and one committee warning:

- **Committee already said:** “This is going to be a PhD in software engineering” (when you presented the tool).
- **Defense audience:** Civil engineering specialists. They will judge whether this is a **civil engineering** PhD.
- **Journal (e.g. Nature):** May like broad impact, but the thesis and defense come first.

So the real question is: **Which framing protects the PhD and satisfies the committee?**

---

## The tension

| Framing | Pros | Cons |
|--------|------|------|
| **General method + civil as case study** | Good for broad journals; method is reusable. | Committee may say again: “So the contribution is the software; civil is just an example.” Defense in front of civil engineers becomes harder: the “main thing” looks like the pipeline, not the civil engineering problem. |
| **Civil engineering first, pipeline as method** | Committee and examiners see: problem = durability/LCA; solution = extraction pipeline; evidence = NT BUILD 492. The **contribution** is clearly in civil engineering. | You might worry about journal scope; in practice many strong journals accept domain-led papers with a clear method. |

---

## Honest recommendation: Civil engineering first (for the PhD and defense)

**Prioritize the thesis and the committee.** Frame the **thesis and the main paper** as **civil engineering**, with the pipeline as the **method** you use to solve a civil engineering problem.

**Why this is the option that can save the PhD:**

1. **Committee’s concern was real.** They said “this will be a PhD in software engineering.” A **general** paper (“we built a general tool and applied it to civil engineering”) puts the **tool** at the center. A **civil-engineering-led** paper puts the **problem and impact** at the center: “We need reliable durability data for LCA and meta-analysis; we developed and validated a pipeline to extract it from literature; here is our case study on NT BUILD 492 chloride migration.” The pipeline is the **how**, not the **main contribution**. That directly addresses the committee.

2. **Defense in front of civil engineers.** The story they need to hear is: “This is a civil engineering PhD. The problem is durability data locked in PDFs. We built a pipeline to turn that literature into structured data. We validated it on NT BUILD 492. Here are the results and the impact on our field.” If the paper is general-first, the first thing they see is “a general extraction method” — and the risk is they again see software. If the paper is civil-first, the first thing they see is **durability, chloride migration, LCA, sustainability** — and the pipeline is clearly in service of that.

3. **Paper length.** A general-framework paper often needs: general intro, general method, general discussion, **plus** a full case study. That can get long. A **civil-engineering-led** paper can be **tighter**: problem (durability data, LCA), method (pipeline, schema, prompts), case study (NT BUILD 492), results, discussion (impact on durability and sustainability). You don’t need a long “general applicability” section — one short paragraph in the Discussion is enough (“The same approach could be applied to other test methods or domains by providing a schema and prompts”). So civil-first can actually **shorten** the paper.

4. **You can still publish in a strong journal.** Nature Communications (and similar journals) publish **domain-led** papers where the contribution and impact are in the domain and the method is clearly described. The title and abstract can lead with **concrete durability** or **chloride migration** or **sustainability**; the Methods section describes the pipeline; the Results are NT BUILD 492. That is still publishable. You don’t have to choose “general for Nature” at the cost of the PhD.

---

## How to frame it (civil engineering first)

- **Title:** Lead with the civil engineering / durability problem or outcome.  
  Example: *“From unstructured literature to structured durability data: schema-driven extraction and validation for chloride migration (NT BUILD 492)”* or similar. The reader sees **durability** and **chloride migration** first.

- **Abstract:** Start with the **civil engineering problem** (durability data in PDFs; need for LCA, meta-analysis, service life). Then: we present a pipeline (schema, prompts, validation) and apply it to NT BUILD 492 chloride migration. Results: N papers, metrics, limitations. Here we show that [impact on durability data / extraction time / quality]. No need to say “general method” in the first sentence.

- **Introduction:** Why **durability data** matter (civil engineering, sustainability, codes). Why **literature** is underused (data in PDFs; manual extraction doesn’t scale). Gap: reproducible extraction for our community. We present a pipeline and validate it on NT BUILD 492 chloride migration. The **contribution** is to civil engineering (reliable data for the community); the **method** is the pipeline.

- **Methods:** Describe the pipeline (schema, master prompt, validation prompt, PDFs → extraction → validation). This is the “how.” It can be written clearly and reused elsewhere, but the **paper** is not titled “A general framework for…” — it’s titled around durability / NT BUILD 492.

- **Results:** Case study = NT BUILD 492. N papers, processing time, extraction and validation results, limitations (e.g. row count, sources to review). Fully civil-engineering-focused.

- **Discussion:** Impact on **durability research, LCA, sustainability** first. Then one short paragraph: the approach is generalizable (other test methods, other domains) by changing schema and prompts. No long “general framework” section.

---

## Summary: Which option to proceed with

- **For the PhD and the committee:** Proceed with **civil engineering first**. The **problem** is durability data (chloride migration, LCA, sustainability). The **solution** is a pipeline you developed and validated. The **case study** is NT BUILD 492. The **contribution** is to civil engineering. The pipeline is the **method**, not the main headline.

- **For the defense:** You tell a civil engineering story. You are not “a software person who did a civil example.” You are “a civil engineering researcher who needed durability data and built/used a pipeline to get it.”

- **For the paper:** Same framing. Civil-engineering-led keeps the paper focused and can keep it shorter. You can still submit to Nature Communications or another strong journal; many such papers are domain-led with a clear, generalizable method.

- **Generalizability:** You don’t hide it. One short paragraph in the Discussion is enough: “The pipeline is general: other test methods or domains can be addressed by providing a schema and prompts.” That satisfies “reusable method” without turning the thesis into a software PhD.

---

## Bottom line

**The option that best protects the PhD is: civil engineering first, pipeline as method, NT BUILD 492 as case study.**  
That addresses the committee’s concern, gives the defense a clear civil engineering narrative, and can keep the paper tight. You can still aim for a strong journal; the framing is civil-engineering-led, not “general tool with a civil example.”
