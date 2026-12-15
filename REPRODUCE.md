# Offline checks

Run from the directory containing `main.pdf`. The PDFs and images are included. No account, access key or network service is required. Use a normal Python interpreter, **not** `-O`; the checks use assertions. The following commands do not install software.

```bash
sha256sum -c SHA256SUMS
python3 -B challenge.py
python3 -B games.py
python3 -B check.py
```

The first two Python programs need only the standard library and the bundled modules. The third uses `ctypes` with the system Z3 shared library (tested with Linux, Python 3.12 and `libz3.so.4` 4.8.12). It treats `unknown` and timeouts as failures, not evidence of infeasibility. Each query has a 20-second limit. Do not use `--write` during verification; it regenerates `exclusion.csv`.

## Checks without the optimization code

`challenge.py` does not import the solver, its certificates or the previous result tables. It uses integer arithmetic and rational fractions.

|Routine|Range and method|Expected results|
|---|---|---|
|`histories`|B=1,2; G=1,…,3; every ordered list with each copy count B+1 or B+2. One initial subset per count vector suffices by relabelling. Group actual failed sets by observed replies. For each unfinished piece try fresh subsets against every compatible world. The maximum completion size tests all second-batch widths at once.|1,218 vectors, 26,308 reply classes across X and E, 6,984 columns, 9,336 full-domain profile bounds. Substituting one domain's cost for the other changes 350 vectors.|
|`capacities`|B=3,…,64; G=2,…,12; G≤W≤max(G,2B+2). For each rank h, a positive vector needs bottom sum at least R=max(h,B+1−⌊W/h⌋). Its total is at least R+(G−h)⌈R/h⌉. Check a balanced vector at the largest such lower bound and one less.|42,979 triples, 16,863 feasible, 136 equalities. Dropping the exceptional rounding rule gives the wrong maximum for two budgets.|
|`frontier`|a=1,…,4. With H=⌊7a/3⌋ and t=11a−H−1 take y=2,t−1,t,t+2. Enumerate all feasible within-class histograms, not ordered labels. With z=y+k skips, at most k repeats are available. Score each read count directly on failure pairs and test the supporting lines.|59,089 histograms in 16 instances. Exactly 32 are tight on the last line. Increasing that slope by 1/100 with intercept fixed fails on 40 rows.|
|`split`|B=1,…,8; y=B,…,B+4; W=y(B+1). Two groups have B+1 and respectively B+1, B+2 or 5G copies. The latter group has 1, ⌊G/2⌋ or G−1 members (deduplicated). Minimize the maximum of two affine costs over feasible mean reads in that group, testing endpoints and the crossing.|357 parameter choices including repeated homogeneous instances with different partitions. The individual cap is strictly binding in 79. Scoring alone accounts for a positive saving in 36; correctness alone in 63.|
|`paired_examples`|All width-sized first subsets and one uniform position shared across pieces; only one piece is attacked. Compare each fixed concentrated input with the introductory table.|132 targets, 20,520 draws. The table gives exact optima by the proposition, not by exhaustive optimization over mixtures.|

## Optimization and exclusion checks

- `games.py` solves 192 heterogeneous instances in `verification/games.csv` using `verification/solver.py`. `verification/recheck.py` enumerates labelled count vectors and checks the rational primal mixtures and dual bounds. There are 112 narrow and 80 wide cases. Expect 936 finite optima, 24 infeasible X instances and 87,755 checked plan inequalities. The table columns `P`, `half`, `CP` refer to maximum detection and costs at P/2 and P. There are 30 and 112 strict increases over EE at these two levels. XE is not a separate column in this collection.
- `check.py` splits at most six plans into six positive rows, allowing duplicates. It counts singleton and pair skip patterns with integer variables, but leaves weights real. It excludes a **relaxation** of necessary conditions for n=3,…,9 and a=1,…,n−2 with one to five low rows (140 infeasible queries). Three controls must be satisfiable: the endpoint, dropping the ordinary detection bound, and dropping the special incidence restrictions. The program also compares the two Figure 4 designs against `verification/witness.csv` on 132 targets. These are different from the 132 targets in the introduction.

## Rebuilding the documents

```bash
python3 -B figures.py
bash build.sh
python3 -B guide.py
```

The first step is optional (Matplotlib 3.6.3 and Pillow 10.2.0). The second runs pdfLaTeX three times with shell escape disabled. It requires the usual AMS packages, `geometry`, `booktabs`, `graphicx` and Poppler's `pdfinfo`. The final log is checked for warnings and missing glyphs. The last step is optional; it reads `guide.html` and `assignments.png` and uses `python-docx`, `lxml`, LibreOffice, Noto Sans CJK SC and `pdfinfo`. Run integrity checks before rebuilding. PDF metadata, fonts and different tool versions may affect bytes or page breaks.
