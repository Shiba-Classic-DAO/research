# The Structure-Hiding Problem for Algebraic Lattices

Shiba Classic Research · Research note 1.0 · 11 December 2026 · Preprint

[Read the paper](structure_hiding_problem.md) · [Run the checks](shp-checks.cjs) · [Inspect all results](results.json)

Can an owner keep the fast arithmetic of a polynomial-ring matrix while making the public matrix and its noisy target look like an ordinary dense system? The paper gives a test that recognizes the origin with negligible error for every allowed family as the ring degree grows. Its deterministic version takes exponential time in the ring degree. A randomized version takes subexponential time using a bounded-error LWE search result. Whether any family hides its origin from every polynomial-time observer (SHP-A) remains open.

Section 5 distinguishes recovering a family key from recovering usable coordinates. Section 6 defines 24 candidate families and reports what the public tests measured for them.

## Reproduce the results

Run the following command from this folder with Node.js. The program uses only the built-in crypto module. The recorded runs used Node.js 26.13.1.

~~~sh
node shp-checks.cjs exact
~~~

This enumerates 390,625 degree-two arrays, evaluates two degree-four target-coset examples, and computes nine rows of finite bounds. Of the 386,880 full-column-rank arrays, the systematic-form test rejects 288,000 and the projector test rejects 90,240.

[Appendix B](structure_hiding_problem.md#appendix-b-reproducing-the-finite-checks) gives the seven additional commands for the candidate experiments. The [results file](results.json) records the command and its decoded JSON output for each of the eight runs. Seeds for the simulations, trial counts and ring degrees appear in the commands. The standalone program matches the code in Appendix B.

[Text and data © Shiba Classic, CC BY 4.0](../LICENSE) · [Code, including the copy in Appendix B, Apache-2.0](../LICENSE-CODE)
