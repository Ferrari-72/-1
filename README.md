# The Price of Concentrating Failures in Two-Batch Retrieval

[English manuscript · 15 pages](main.pdf) · [中文导读 · 1 页](guide.pdf) · [Offline verification](REPRODUCE.md)

**审阅稿，2026 年 12 月 14 日。** 想请教的是：把所有失效放在同一片上测试，什么时候只是换了一套计分方式，什么时候连读者必须完成的任务也变了？

每片都必须实际读到有效副本。两批各有独立的硬宽度上限，整批计费；对手在读者随机化之前固定失效位置。X 允许至多 B 处失效，E 只允许恰 B 处失效集中在同一片。第一字母是零错范围，第二字母是取最坏期望的计分范围。

|首批和次批的共同宽度|全域 XX|只改计分 XE|再放宽零错 EE|XX/EE|
|---|---:|---:|---:|---:|
|4：6 片，每片 2 份，B=1|8|23/3|23/3|24/23|
|6：8 片，每片 6 份，B=2|12|12|23/2|24/23|

**若只看一处，建议看第 6–7 页。** 同一比值来自相反的原因。分解命题允许任意副本数，但要求跳过的片刚好能占满第二批，并有足够的跳过片。它不是一般宽度的分解公式。

## Questions for readers

1. **Model and price (pp. 3–8).** Can the two savings be obtained directly from a known search or covering model? Which assumption is essential? The formula on pp. 6–7 is for saturated narrow widths, not all widths.
2. **Exact frontier (pp. 8–10).** Is there a nonstandard plan, possibly leaving width unused, that escapes the supporting inequalities in (11)?
3. **Support (pp. 11–14).** Does the six-row argument cover arbitrary positive real weights, including splits into duplicate plans? Is there a closer precedent for the fixed-size, bounded-entropy implementation?

Page or equation numbers and counterexamples are especially useful. A comment on just one question is welcome. The program checks finite instances; the general arguments are in the manuscript. No software is needed to read either PDF.

**Status.** Research draft, not a submission. AI tools assisted with derivations, proof development, code, figures and writing. Independent human verification, authorship approval and a full priority review are outstanding. No claim of endorsement or publication is intended.
