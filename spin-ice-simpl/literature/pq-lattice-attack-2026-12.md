# Note: the November 2026 quantum attack on structured lattices

**Status:** from news and agency pages read on 7 December 2026. Anthropic's own papers were not
read (the X post answered 402; the repository was not fetched). Relevant because the project's
key designs assume ML-KEM / ML-DSA.

## What was found

- Around 30 November 2026 Anthropic published four papers, with Lean 4 proofs, in which
  unreleased Claude models found a **quantum** algorithm that is asymptotically faster against
  some versions of Ring-LWE and Module-LWE (one consultancy summary: some Module-LWE and
  Module-SIS instances in quasi-polynomial time).
  Source: https://thehackernews.com/2026/12/anthropics-ai-discovers-new-attack-on.html
- **No improvement in classical attacks** on any mainstream lattice system (same source).
- **No practical effect on the standards:** reviewers call the cost "galactic"; even 2^1000
  quantum operations fall far short of attacking ML-KEM-512 or ML-DSA-44. The advantage grows
  with the ring dimension n, which ML-KEM and ML-DSA fix at 256. Anthropic's long-term
  confidence in structured lattices is lower.
- Singapore CSA: no current practical threat; keep migrating to ML-KEM and ML-DSA; timelines
  unchanged. https://www.csa.gov.sg/alerts-and-advisories/advisories/ad-2026-020/
- Hash-based signatures (SLH-DSA) and code-based schemes are listed as unaffected and
  unstructured lattices (FrodoKEM) as gaining confidence, by a vendor blog only:
  https://www.encryptionconsulting.com/anthropic-ai-lattice-cryptography-attack-ml-kem-ml-dsa/
- No source read links the result to any model being withheld.

## Recommendations seen

Keep migrating; use hybrid schemes (classical + post-quantum); choose the highest security
level; build systems so that schemes can be swapped.

## For the project

- ML-KEM and ML-DSA are not broken. A classical attacker gains nothing; a quantum attacker gains
  nothing practical today.
- Design rule worth adopting: hybrid signatures and key exchange, the highest parameter set, and
  crypto agility (the scheme is a parameter, not a constant). A hash-based scheme (SLH-DSA) is the
  conservative option where signature size does not matter.
