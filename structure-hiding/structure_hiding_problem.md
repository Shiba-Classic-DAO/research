# The Structure-Hiding Problem for Algebraic Lattices

**Fast private arithmetic and the recognition of module-LWE samples**

Shiba Classic Research · Research note 1.0 · 11 December 2026 · Preprint

## Abstract

Can a matrix with fast private module arithmetic be published, together with a noisy target, in coordinates that hide its origin? We define the Structure-Hiding Problem (SHP) for a rank-conditioned random module map over a negacyclic ring. The public transcript contains the expanded matrix. The owner retains a quasilinear representation, and the secret change of sample coordinates has bounded Euclidean distortion in both directions. For every admissible family, the matrix distribution has statistical distance close to one from the dense reference. Some classes, including all integral isometries, admit polynomial-time recognition.

Our main result is a family-independent classical test on one transcript with negligible error in each branch. Exhaustive ternary feasibility gives a deterministic running time exponential in the ring degree. A bounded-error LWE search result of Lin and Vasudevan gives a randomized running time subexponential in that degree. The proof combines two observations. Many nonunit rows usually remove every ternary representative of the target coset. Few such rows leave a symmetry detectable after a short enumeration, including when the image has singular Gram matrix. We also characterize recovery of a compatible generating key in terms of one-way functions and report reproducible tests of 24 explicit families. Whether any admissible family hides its origin from every uniform polynomial-time observer remains open.

## 1. The question and its scope

In module learning with errors (module-LWE), the public data are a matrix $A$ and a target
$b=As+e$ generated using a hidden secret $s$ and a short error $e$. The entries of $A$ are ring
elements. In coefficient coordinates, a single polynomial determines a whole matrix block. A holder of the compact
description can apply that matrix by polynomial multiplication. An observer who knows the
coefficient coordinates can recognize the blocks without looking at $b$. We ask whether both
facts can hold in different coordinate systems for the same equations. [[1]](https://doi.org/10.1007/s10623-014-9938-4)

An observer might recognize the origin of the equations, recover coordinates for fast arithmetic,
or solve for the secret. We call the decision question the **Structure-Hiding Problem (SHP)**.
Its positive answer **SHP-A** asks for one family hiding the full transcript. As a precise
recovery counterpart, **SHP-B** asks whether for every family an efficient observer can
recover a compatible presentation with nonnegligible probability (§5.1). We use the same
uniform quantum polynomial-time convention for both. Proposition 8 shows that SHP-B would
rule out SHP-A. Theorem 2 characterizes this particular choice of recovery witness.
The motivating recovery question also allowed quasipolynomial time and asked for the fast coordinates themselves. That running time could coexist with polynomial-time hiding. Section 5.1 formulates recovery without a generating key so that the distinction is explicit.

We give the observer the entire expanded matrix, paying for one field element per entry. This
gives up the communication advantage of sending a compact matrix description. What the owner
retains is fast matrix application in private coordinates. Can that computational advantage
coexist with a public transcript indistinguishable from dense LWE? A public-key application
would also have to specify how anyone can encrypt or verify and account for the data
released to support that operation. Frodo, for example, generates its public LWE matrix from
a short seed. The broader goal of a public random-looking matrix with fast private application
has conditional constructions in the literature on *trapdoored matrices*. SHP requires the
matrix to arise by changing the coordinates of an independently sampled module map and
requires the same left change on the noisy target (§7). [[2]](https://eprint.iacr.org/2016/659)
· [[17]](https://arxiv.org/abs/2502.13065)

## 2. A decision problem with two samplable distributions

### 2.1 Parameters and coordinates

Let $n=2^\ell\ge 2$ grow through the powers of two. Fix integers $1\le k<m$, independent of $n$.
Write $N=kn$ and $M=mn$. For a concrete family let $q$ be the least prime greater than $n^2$.
Thus $n^2<q<2n^2$ by Bertrand's postulate. All algorithms receive these public parameters. No
splitting hypothesis on $q$ is needed for this family. Results stated below for other primes
will say so explicitly.

Set $R_q=\mathbb F_q[x]/(x^n+1)$. Write coefficients in ascending order as column vectors.
Multiplication by $a\in R_q$ has matrix $M_a$ in these coordinates. If $\Phi=M_x$, then
$\Phi$ shifts the coordinates with a minus sign at the wraparound, $\Phi^t\Phi=I_n$, and
$C=\{M_a:a\in R_q\}=\mathbb F_q[\Phi]$ has dimension $n$. Indeed $M_a$ applied to the vector
of the constant polynomial $1$ determines $a$. Write $D_j=I_j\otimes\Phi$. For an $m\times k$
ring matrix $A$, let $\bar A$ be its $M\times N$ coefficient matrix. Ring linearity gives

$$
D_m\bar A=\bar A D_k.
$$

These operators act on two different spaces. The column space also specifies a full-rank
integer lattice. For a subspace $U\subseteq\mathbb F_q^M$, let
$\Lambda(U)=\{v\in\mathbb Z^M:v\bmod q\in U\}$. If $\dim U=N$, its index in $\mathbb Z^M$
is $q^{M-N}$. In the original ring coordinates $\Lambda(\operatorname{im}\bar A)$ inherits
the block rotation $D_m$. A unimodular left change carries $\Lambda(U)$ onto $\Lambda(TU)$
and conjugates that rotation to $T D_m T^{-1}$, while a right change
preserves $U$. In particular, both ensembles have the same lattice index.

### 2.2 Admissible changes of coordinates

A candidate is one uniform family of public algorithms, fixed for all $n$, keyed by a uniform
bit string $\kappa$. Its public length $h(n)=\widetilde O(n)$ is computable in polynomial time.
Given the public parameters and the key, the algorithms specify an integral unimodular
$M\times M$ matrix $T$ and an invertible $N\times N$ matrix $S$ over $\mathbb F_q$.
They depend only on the key and the parameters.
Assume, for every key, the Euclidean operator-norm bounds

$$
\max(\|T\|_{2\to2},\|T^{-1}\|_{2\to2})\le B_n,\qquad
B_n=\lceil\log_2(2n)\rceil^2 .
$$

Operations over $\mathbb F_q$ use the reductions of $T,T^{-1}$ modulo $q$. Key preparation and each application of $T,T^{-1},S,S^{-1}$ to a field
vector must take $\widetilde O(n)$ bit operations. The private key, prepared state and working
storage must each fit in $\widetilde O(n)$ bits. Here $\widetilde O(n)$ allows a fixed power of $\log n$. Parameter generation is deterministic, uniform and polynomial-time in $n$. It is a
one-time public cost and supplies no advice string. The norm restriction is a choice of model. It admits signed permutations
and sparse unimodular shears, and it gives an explicit error budget in a fixed metric.

**Lemma 1 (sparsity of the sample coordinate changes).** Each row and column of $T$ and
of $T^{-1}$ has at most $B_n^2$ nonzero entries, each of absolute value at most $B_n$.
For fixed $m$, each matrix therefore has at most $M B_n^2=O(n\log^4 n)$ nonzero entries.

**Proof.** For $V=T$ or $T^{-1}$, the $j$-th column satisfies
$\sum_i V_{ij}^2=\|V e_j\|_2^2\le B_n^2$, where $e_j$ is a standard basis vector.
Both matrices are integral by unimodularity, so each nonzero entry contributes at least
one to the sum. Applying the same argument to $V^t$, which has the same operator norm,
gives the row bounds. ∎

Thus the norm restriction itself limits each output coordinate to $O(\log^4 n)$ input
coordinates with integer weights of magnitude $O(\log^2 n)$. This allows changes to every
row. For example, at $n\ge 4$ a block diagonal matrix with repeated blocks
$\left(\begin{smallmatrix}2&3\\3&5\end{smallmatrix}\right)$ is admissible on the sample side.
Each block has determinant one. The Frobenius norm of both the block and its inverse is
$\sqrt{47}<B_n$, and the Frobenius norm bounds the Euclidean operator norm from above.

**Lemma 2 (counting the left changes).** Put $b_n=\min(M,B_n^2)$. The number of distinct
admissible left changes is at most

$$
H_n=(1+2M B_n)^{M b_n}=2^{O(n\log^5 n)}.
$$

**Proof.** By Lemma 1, each row can be encoded in $b_n$ slots. List its nonzero positions
and signed values in order of position and pad the remaining slots. Each slot is empty or
contains one of $2M B_n$ position–value pairs. Counting these choices over all $M$ rows
gives the bound. ∎

Each $T$ therefore has a description of $O(n\log^5 n)$ bits regardless of the key that
selected it. The norm places no restriction on the right map $S$, and counting distinct
maps does not fix their sampling probabilities. The length bound on the joint key remains
a model condition. The test in §2.5 uses only the bound on left maps.

Given $(A,b)$ the owner keeps the ring coefficients, $b$ and the private key. The public pair is

$$
Y=T\bar A S,\qquad z=Tb.
$$

The owner applies $Y$ to a vector $v$ by computing $Sv$, applying the compact $A$, and applying
$T$. Storage and application are quasilinear for fixed $m,k$. For example, pack two polynomials
with coefficients in $[0,q)$ into nonnegative integers in a power-of-two base larger than
$n(q-1)^2$. Integer multiplication then gives their ordinary convolution without carries between
coefficients. Fold the upper coefficients back with a minus sign and reduce modulo $q$.
The packed integers have $O(n\log n)$ bits, so fast integer multiplication suffices. Fully split
number-theoretic transforms (NTTs) are another option for suitable parameters. Even ML-KEM's
standard NTT illustrates a different factorization, with 128 quadratic components at degree 256.
[[3]](https://www.texmacs.org/joris/nlogn/nlogn.pdf) · [[4]](https://nvlpubs.nist.gov/nistpubs/fips/NIST.FIPS.203.pdf#page=33)

The challenger pays separately to materialize and serialize the public pair. Its matrix alone
occupies $MN\lceil\log_2 q\rceil$ bits in the encoding below. Thus the efficiency requirement is
on the owner's private representation and repeated applications. Publishing an efficient
evaluation circuit or its seed would change the observer's input and require a different game.

### 2.3 The experiment

Choose a fair bit. Give the observer one of the following transcripts.

1. **Structured branch.** Draw $A$ uniformly from $R_q^{m\times k}$, resampling until $\bar A$
   has full column rank over $\mathbb F_q$. Draw $s$ uniformly from $\mathbb F_q^N$ and the
   $M$ coefficients of $e$ independently and uniformly from $\{-1,0,1\}$. Draw an independent
   key $\kappa$. Set $b=\bar A s+e\bmod q$ and return $(Y,z)$ from §2.2.
2. **Dense branch.** Draw $Y$ uniformly from $\mathbb F_q^{M\times N}$, resampling until it
   has full column rank. Draw independent $u$ uniform in $\mathbb F_q^N$ and $e'$ from the
   same ternary product distribution. Return $(Y,Yu+e'\bmod q)$.

Both branches send the same public parameters, then the matrix in row-major order and the
target, with every field element encoded as its least nonnegative representative in
$\lceil\log_2 q\rceil$ bits. There are no additional samples, keys or evaluation oracles.
To see that the structured sampler is efficient, take the determinant of the top $N$ rows.
It is a polynomial of degree at most $N$ in the independent ring coefficients, nonzero at a matrix with $I_k$ on
top. Its vanishing probability is at most $N/q$ by the polynomial identity bound. Thus
exact rejection sampling has expected polynomial cost. In a strict polynomial-time model,
capping the independent trials at a polynomial in $n$ gives negligible statistical error
for both branches, including the draws of uniform field elements and ternary coefficients.
In the dense branch the full-column-rank probability before conditioning is $p_{M,N}$, where

$$
p_{J,N}:=\prod_{j=0}^{N-1}(1-q^{j-J})\quad(J\ge N).
$$

The transformed relation is $z=Y(S^{-1}s)+Te\bmod q$. The new secret is uniform even conditional
on the key and matrix. The integer vector $Te$ has length at most $B_n\sqrt M$. Every integer lift of $z$
is within that distance of $\Lambda(\operatorname{im}Y)$. The coefficients of $Te$
may be correlated. That difference is part of the full transcript experiment. The
**matrix-only** experiment gives the observer just $Y$. Any test using $Y$ alone works without
change on the full transcript.

For a binary test $D$, define its advantage as the absolute difference between its
probabilities of returning 1 in the two branches. **SHP for $(k,m)$** asks whether an
admissible family makes this advantage negligible in $n$ for every uniform quantum
polynomial-time observer on the classical transcript. Negligible means smaller than $n^{-c}$
eventually for every constant $c>0$. Replacing quantum observers by classical probabilistic
polynomial-time observers defines the classical version. Our explicit matrix and feasibility
tests are classical. The reductions preserve the observer class. The smallest parameter pair in the question is $k=1,m=2$.

**Statistical distance for every admissible family.** Let $\mathcal S_n$ be the support of
the structured public matrix $Y$ for a fixed admissible family. Each matrix in $\mathcal S_n$
arises from a key and the $mkn$ field coefficients of $A$. The dense branch is uniform
on its $p_{M,N}q^{MN}$ full-column-rank matrices. Hence

$$
|\mathcal S_n|\le 2^{h(n)}q^{mkn},\qquad
\Pr_{\rm dense}[Y\in\mathcal S_n]\le
\delta_n:=\frac{2^{h(n)}q^{mkn}}{p_{M,N}q^{MN}} .
$$

For fixed $m,k$, $\delta_n$ is negligible because $MN-mkn=mk(n^2-n)$, the key has
$\widetilde O(n)$ bits and $p_{M,N}$ tends to one. The support test selects the structured
branch exactly when $Y\in\mathcal S_n$. Its advantage is at least $1-\delta_n$, so with the
fair branch bit it succeeds with probability at least $1-\delta_n/2$. The same event gives
statistical distance at least $1-\delta_n$ for both the matrix distributions and the full
transcript distributions.

**Cost of recognizing the support.** For each fixed admissible family, matrix support
membership is in NP. A verifier checks the rank and uses an $h(n)$-bit key as its witness.
It applies the inverse coordinate changes and tests each resulting block for membership
in $C$ (§5.1). Trying every key therefore implements the support test in deterministic time
$2^{h(n)}\operatorname{poly}(L)$, where $L$ is the transcript length in bits. The matrix and
target occupy $(MN+M)\lceil\log_2 q\rceil$ bits, so $L=\Theta(n^2\log n)$ including the
binary public parameters. The running time is thus at most $2^{\widetilde O(\sqrt L)}$,
which is subexponential in $L$.

On the equal mixture of the matrix sources, the membership label differs from the true
branch only when a dense draw lands in $\mathcal S_n$, with overall probability at most
$\delta_n/2$. Hiding would therefore require that no efficient observer predict this NP
membership label with nonnegligible advantage over a fair guess on that mixture. For the
full transcript, hiding must also hold against observers using the target.

### 2.4 Why condition on full column rank?

Consider the *unconditioned* samplers. For our powers of two $n$ and odd prime $q$, the roots
of $x^n+1$ are precisely the primitive $2n$-th roots. Their Frobenius orbits all have length
$d=\operatorname{ord}_{2n}(q)$, the multiplicative order of $q$ modulo $2n$. Hence the Chinese
remainder theorem gives $n/d$ field components, each of size $q^d$. A uniform ring matrix gives
independent uniform $m\times k$ matrices in these components. Its coefficient matrix is
injective exactly when each component matrix is injective, so

$$
\Pr[\operatorname{rank}\bar A=N]
=\left(\prod_{j=0}^{k-1}(1-q^{-d(m-j)})\right)^{n/d}.
$$

The least-prime family in §2.1 exhibits complete splitting at $(n,q)=(2,5)$ and $(4,17)$.
In both cases $d=1$, giving two and four linear factors, respectively. At $(8,67)$ the
component degree is four, giving two quartic factors. Rank is observable under every
admissible change of coordinates. In one component the drop probability is at least
$q^{-d(m-k+1)}$. In the dense branch it is at most $q^{-(M-N+1)}/(1-1/q)$. Thus the rank
test has inverse-polynomial advantage along any infinite subsequence with bounded $d$.
If $d$ tends to infinity, a union bound over the components and the $k$ factors puts the
structured drop probability at most
$(n/d)kq^{-d(m-k+1)}$, which is negligible as well. Conditioning both branches removes this
test regardless of how $d$ varies along our prime sequence.

### 2.5 A family-independent test for ring invariance

**Proposition 1.** There is a single deterministic matrix-only test, depending only on the
public parameters, that accepts every structured input from every admissible family. It takes
$H_n\operatorname{poly}(L)$ bit operations, hence $2^{o(L)}$ time in the transcript length
$L$ of §2.3. On a dense full-column-rank input it accepts with probability at most
$\min(1,H_n\alpha_n)$, where $\alpha_n$ is the fraction of $N$-dimensional subspaces
of $\mathbb F_q^M$ invariant under $D_m$. For the parameters of §2.1,

$$
\alpha_n=\bigl(1+O(n/q)\bigr)q^{-k(m-k)(n^2-n)}.
$$

In particular the dense acceptance probability is negligible. The test allows any invertible
right change.

**Proof.** Enumerate the row encodings counted in Lemma 2. Retain well-formed matrices $V$ that
are invertible modulo $q$. Accept if any such $V$ gives a subspace
$U_V=\operatorname{im}(V^{-1}Y)$ with $D_m U_V\subseteq U_V$. This is a rank test over
$\mathbb F_q$ and takes polynomial time per encoding. The enumeration may include matrices
outside the norm bound. It includes the true $T$, for which $U_T=\operatorname{im}\bar A$
is invariant by ring linearity. For each fixed retained $V$, the map $Y\mapsto V^{-1}Y$
is a rank-preserving bijection on the set of full-column-rank matrices over $\mathbb F_q$.
It therefore preserves the uniform law conditioned on full column rank used in the dense
branch. Each $N$-space is the image of exactly $|GL_N(\mathbb F_q)|$ such matrices, one
per ordered basis. Consequently $U_V$ is uniform on the Grassmannian.

To count the invariant spaces, put $d=\operatorname{ord}_{2n}(q)$, $t=n/d$ and $Q=q^d$.
Use the Gaussian coefficient
$\binom{a}{b}_u=\prod_{j=0}^{b-1}(u^a-u^j)/(u^b-u^j)$, which counts $b$-spaces in
$\mathbb F_u^a$ by counting ordered independent vectors and dividing by the number of bases.
Identify the ambient space with $R_q^m$. A subspace stable under multiplication by $x$ is
stable under every polynomial in $x$, hence is an $R_q$-submodule. The CRT idempotents of
§2.4 split it into $t$ subspaces of $\mathbb F_Q^m$, one in each field component. Conversely,
every such choice gives an invariant subspace. If the component dimensions are $r_i$, its
dimension over $\mathbb F_q$ is $d\sum_i r_i$. Thus the exact fraction is

$$
\alpha_n=
\frac{1}{\binom{M}{N}_q}
\sum_{\substack{0\le r_1,\ldots,r_t\le m\\ r_1+\cdots+r_t=kt}}
\prod_{i=1}^{t}\binom{m}{r_i}_Q .
$$

Full-rank ring images have $r_i=k$ throughout. The test also accepts invariant images
with other profiles. To bound their contribution, the Gaussian product gives, for $u\ge5$,

$$
u^{b(a-b)}\le\binom{a}{b}_u\le c_u u^{b(a-b)},\qquad
c_u=\bigl(1-1/(u-1)\bigr)^{-1}=1+O(1/u).
$$

Indeed the normalized denominator is at least $1-\sum_{j\ge1}u^{-j}=1-1/(u-1)$,
and each normalized numerator factor lies between its denominator counterpart and one. On the
profiles in the sum,
$\sum_i r_i(m-r_i)=tk(m-k)-\sum_i(r_i-k)^2$. The balanced profile alone contributes at
least $Q^{tk(m-k)}$. After dividing by this power, the entire numerator is bounded above by

$$
\left(c_Q\sum_{r=0}^{m}Q^{-(r-k)^2}\right)^t=1+O(t/Q).
$$

Here dropping the sum constraint gives the upper bound, $m$ is fixed, and $t/Q\le n/q$
tends to zero. The denominator is $q^{N(M-N)}(1+O(1/q))$ by the same Gaussian bound.
Their ratio gives the stated estimate. A union bound over the $H_n$ encodings finishes
the proof, since $n\log^5 n=o(n^2\log q)$ in our prime family. ∎

**Finite check.** For $n=2,\ q=5,\ m=2,\ k=1$, the profiles $(0,2),(1,1),(2,0)$ contribute
$1,36,1$ planes, respectively. Enumerating all $\binom{4}{2}_5=806$ planes gives exactly
38 invariant planes. Thus one fixed candidate accepts $38/806$ of the dense inputs. This
count is per candidate, before taking the union.

The search in Proposition 1 tests a necessary property of the column space. The key search
in §2.3 recognizes a particular family's exact support and can take fewer trials when that
family has a short key.

**What can a single transcript reveal?** For fixed $k,m$, the following guarantees use the advantage convention of §2.3. All running times are classical. A known left change means that its value is available to the observer.

| Information or class | Data used | Running time | Guarantee |
| --- | --- | --- | --- |
| Known left change | Matrix | Polynomial | Advantage $1-\alpha_n$ by undoing the change and testing invariance |
| Hidden signed permutation | Matrix | Polynomial | Advantage at least $1-O(n^{-2})$ (Proposition 3) |
| Polynomial dictionaries for both inverse maps | Matrix | Polynomial | Advantage $1-\operatorname{negl}(n)$ (Proposition 5) |
| Arbitrary admissible family | Full transcript | Randomized $2^{O(n/\ln\ln n)}$ | Negligible error in each branch using bounded-error search [23] (Theorem 1) |
| Arbitrary admissible family | Full transcript | Deterministic $3^{\min(N,\lceil M/2\rceil)}\operatorname{poly}(L)$ | Negligible error in each branch (Theorem 1) |
| Arbitrary admissible family | Matrix | Deterministic $H_n\operatorname{poly}(L)$ | Accepts every structured matrix, negligible dense acceptance (Proposition 1) |
| Arbitrary admissible family | Full transcript | Polynomial | Existence of a family hiding against all such observers is SHP-A |

Here $\operatorname{negl}(n)$ denotes a negligible function. In particular a subexponential test in the bit length $L$ need not be subexponential in $n$. Theorem 1 attains the latter bound when using [23].

## 3. Recognizing the matrix in polynomial time

### 3.1 A right change preserves a public systematic form

The identity left change is covered by both the known-change test of §2.5 and the isometry
test of §3.3. The systematic form has a separate use here. It exposes the multiplication
blocks directly and yields an exact rejection probability that can be checked even where
the projector bound is vacuous.

**Proposition 2.** If $T=I_M$, there is a polynomial-time matrix-only test for every invertible
$S$, including choices with no efficiency bound. Its advantage in §2.3 is

$$
\frac{p_{N,N}}{p_{M,N}}\left(1-q^{-k(m-k)(n^2-n)}\right).
$$

**Proof.** Write $Y_1$ for the top $N\times N$ square part of $Y$. The test returns
“structured” if $Y_1$ is singular. Otherwise compute the lower $M-N$ rows of $YY_1^{-1}$
and test whether each of their $k(m-k)$ blocks belongs to $C$. Membership is linear algebra
over $\mathbb F_q$.

On a structured input $Y=\bar A S$, invertibility of $Y_1$ gives
$YY_1^{-1}=\bar A\bar A_1^{-1}$, where $\bar A_1$ consists of the top $k$ ring rows in
coefficient coordinates. An invertible ring-linear map has a ring-linear inverse, as follows
by multiplying its intertwining identity by that inverse. Thus the remaining blocks are
multiplication matrices. The structured input is accepted in both cases.

On an unconditioned dense input, $Y_1$ is invertible with probability $p_{N,N}$. Given that
event, the lower rows after right multiplication by $Y_1^{-1}$ are uniform. Each block belongs
to $C$ with probability $q^{n-n^2}$, independently. Every rejection has full column rank, so
conditioning divides its probability by $p_{M,N}$. This gives the stated advantage. ∎

The fixed choice of $Y_1$ determines the leading loss in this test. For the parameters of
§2.1, $p_{N,N}=\prod_{i=1}^{N}(1-q^{-i})=1-q^{-1}+O(q^{-2})$. Both $1-p_{M,N}$ and the
block acceptance term $q^{-k(m-k)(n^2-n)}$ are negligible in $n$. The advantage is therefore
$1-q^{-1}+O(q^{-2})=1-\Theta(n^{-2})$. This per-candidate false-positive rate is too large
for a union bound over the $H_n$ encodings in §2.5. The invariant-space count there gives
the smaller rate needed for that search.

Outside the rectangular model there is a simple limitation of the systematic-form argument. Take $m=k=1$ and condition both matrices to be invertible.
If $S$ is uniform in $GL_n(\mathbb F_q)$ and independent of $A$, then $M_a S$ is exactly uniform
in that group for every invertible $M_a$. With a uniform independent secret, the target in each
branch is also uniform independently of the output matrix. The two conditioned joint laws agree.
This example uses an unrestricted dense right change. It identifies the limitation of the
normal-form argument. Both matrix images are the entire space in this case.

### 3.2 Common conjugation and a two-dimensional counterexample

For $k=1$ the original blocks $B_i=M_{a_i}$ commute. Under a common conjugation
$B_i\mapsto P B_i P^{-1}$, their common centralizer becomes $P Z P^{-1}$ for the original
centralizer $Z$. This follows by multiplying each commutation equation on the left by
$P^{-1}$ and on the right by $P$. The space $Z$ contains $C$ and can be larger, for example
when all $B_i$ are scalar. If its dimension is exactly $n$, equality with $C$ follows.

Even the test that two output blocks commute gives an advantage in the common-conjugation case.
For independent uniform square blocks, the first is scalar with probability $q^{1-n^2}$.
Otherwise its centralizer is a proper linear subspace, which contains the second block with
probability at most $1/q$. Under the dense full-rank conditioning the upper bound on this
acceptance probability becomes $(q^{1-n^2}+1/q)/p_{M,N}$. A decision therefore requires
less information here than computing the centralizer.

Short transformations can defeat this particular centralizer measurement. For an exact example,
work over $\mathbb F_5$ with $n=m=2$, $k=1$, and stack the two multiplication matrices

$$
B_1=I_2,\qquad B_2=\begin{pmatrix}0&-1\\1&0\end{pmatrix}.
$$

Their common centralizer has dimension two. Put $D=\operatorname{diag}(1,-1)$. Applying $D$
on the left of the first block alone leaves both block boundaries intact. The outputs $D,B_2$
have only scalar matrices in their common centralizer. Commutation with $D$ forces a matrix
to be diagonal, and commutation with $B_2$ equates its two diagonal entries. Alternatively,
exchange rows 2 and 3 of the original stack. The new blocks are $D$ and the matrix that
interchanges the two coordinates. Their common centralizer again consists of scalars. Both
left changes preserve every Euclidean error norm exactly. Both therefore fall under the projector test in §3.3.

### 3.3 The projector for a hidden isometry

For a hidden integral isometry, the projector gives a polynomial-time test without enumerating
candidate sample changes. This proves that efficient recognition is possible even for a
class that can mix rows across every original block boundary. Each column of an integral
orthogonal matrix is a signed coordinate vector, so the change is a signed permutation.
The test allows an arbitrary invertible right change.

**Proposition 3.** Suppose $T^tT=I_M$ over the integers. There is a polynomial-time
matrix-only test accepting every structured input. For $n>1$ and odd prime $q$, put
$\gamma_q=3/(q-1)$. The probability of accepting a dense full-column-rank input is at most

$$
\min\left\{1,\ \frac{1}{p_{M,N}}\left(\gamma_q+
\frac{M-1}{n-1}\left(\gamma_q+\frac{2}{q}\right)\right)\right\}.
$$

In particular the test has advantage at least $1-O(1/q)=1-O(n^{-2})$ for §2.1.

**Proof.** Given $Y$, accept if its Gram matrix $G=Y^tY$ is singular. Otherwise form

$$
H_Y=Y G^{-1}Y^t.
$$

This is the orthogonal projector onto $U=\operatorname{im}Y$ for the standard bilinear form
over $\mathbb F_q$. Invertibility of $G$ gives the direct decomposition
$\mathbb F_q^M=U\oplus U^\perp$. Accept if the first diagonal entry of $H_Y$ occurs at least
$n$ times on the diagonal, including its first occurrence.

For the original structured matrix, $D_m$ preserves the image by the identity in §2.1. It is
orthogonal and invertible, so it also preserves the orthogonal complement. The projector
therefore commutes with $D_m$. The diagonal entries agree along each of the $m$ coordinate
cycles of length $n$ since signs cancel under conjugation. A right change of basis preserves
the image and its projector. Conjugation by the signed permutation $T$ permutes the diagonal
entries. Every structured input with nonsingular Gram matrix consequently passes the test.

First consider a uniform $J\times N$ matrix $W$ with $J\ge N$ before conditioning.
The probability that $W^tW$ is singular is at most $\gamma_q$. Indeed, rank deficiency
of $W$ costs at most $1/(q-1)$ by the full-rank product. If $W$ has full rank but $W^tW$
is singular, its Gram kernel contains a line. For each fixed line change column basis so
its generator is the first coordinate vector. The transformed matrix remains uniform.
Its first column must be nonzero and isotropic, and each other column must be orthogonal
to it. The first event has probability at most $2/q$ by Schwartz–Zippel applied to the
nonzero quadratic form. Conditional on the first column, the remaining orthogonality
equations have joint probability $q^{-(N-1)}$. Summing over $(q^N-1)/(q-1)$ lines adds
at most $2/(q-1)$.

For an unconditioned uniform $Y$, remove rows 1 and $j>1$, denoted by $a,b$, and write
$K=W^tW$ for the remaining rows. There are $M-2\ge N$ rows, so $K$ is singular with
probability at most $\gamma_q$. When $G$ is invertible, the determinant lemma gives
$(H_Y)_{11}=1-\det(G-a^ta)/\det G$, and likewise for $j$. When $K$ is also invertible,
applying the lemma to $K+b^tb$ and $K+a^ta$ gives
$(H_Y)_{11}-(H_Y)_{jj}=(\det K/\det G)(aK^{-1}a^t-bK^{-1}b^t)$.
Thus equality is equivalent to equality of the two quadratic values. Given $W$, the rows
$a,b$ are independent and uniform. Their quadratic difference is a nonzero polynomial because
$K^{-1}$ is symmetric and nonsingular and the characteristic is odd. Its zero probability
is at most $2/q$.

Count first-entry matches at the other $M-1$ positions, setting the count to zero when
$G$ is singular. Its expectation is at most $(M-1)(\gamma_q+2/q)$. Markov's inequality at
threshold $n-1$, followed by adding the singular-$G$ probability and dividing by $p_{M,N}$,
gives the claimed bound. ∎

**Finite check of the systematic-form and projector tests.** At the smallest parameters in §2.1, $n=2$, $k=1$, $m=2$,
and $q=5$, enumerate the $5^8$ arrays with four rows and two columns over $\mathbb F_5$.
Discard arrays of rank below two and apply each proposition's test to the rest. Of the
386,880 remaining arrays, Proposition 2 rejects exactly 288,000, in agreement with its
formula. The projector test rejects 90,240, giving a dense acceptance rate of
$296{,}640/386{,}880$. Proposition 3 bounds that rate by 1 at these parameters. The exact
rate comes from enumeration. On the structured side, exactly 576 of the $5^4$ ordered pairs
of ring elements give stacks of full column rank. All 576 pass both tests, and all 24 row
permutations of each pass the projector test as Proposition 3 predicts.

The projector and its covariance under coordinate permutation are established tools in code
equivalence for codes with trivial hull, meaning $U\cap U^\perp=0$. The feature used here
is the forced repetition along negacyclic coordinate cycles and its probability under the
chosen dense comparison. The proof gives a decision about origin directly from $Y$ and uses
neither the target nor a short-vector oracle. For a general admissible $T$, orthogonality of
the decomposition need not survive, so $H_{T\bar A}$ need not equal $T H_{\bar A}T^{-1}$.
[[5]](https://arxiv.org/abs/1905.00073)

### 3.4 Testing a list of corrections

Let $T=VP$, where $P$ is a hidden signed permutation and $V$ belongs to a public
polynomial-time enumerable list of polynomially many invertible matrices modulo $q$.
The observer knows neither factor. For each candidate $V'$, compute the Gram matrix
of $Y'=(V')^{-1}Y$. Skip singular cases and accept if a remaining projector has at
most $m$ distinct diagonal entries. For the true correction the image is
$P\operatorname{im}\bar A$, which has the diagonal repetitions of Proposition 3.
Before rank conditioning, $\det(\bar A^t\bar A)$ is a polynomial of degree at most
$2N$, nonzero at the matrix with $I_k$ on top. Its probability of vanishing is at most
$2N/q$. Conditioning on full rank divides this bound by a probability tending to one.
Thus structured acceptance is at least $1-O(n/q)$.

For completeness, the dense probability of this stronger diagonal event is negligible,
which allows the polynomial-size union. Condition on the dense image being nondegenerate
and on which orthogonal-group orbit it belongs to over $\mathbb F_q$. Its law is a uniform
orthogonal translate of a representative $U_*$. Fix a constant $h>m$. The first $h$
diagonal entries of its projector are the squared norms of the $U_*$-components of a
uniform ordered orthonormal $h$-frame. Such a frame can be generated by conditioning
$h$ independent uniform ambient vectors on total Gram matrix $I_h$. Indeed the
orthogonal group acts transitively on these frames. Successive norm-one vectors can be
aligned while fixing the earlier ones: at least one of their sum and difference has
nonzero norm, and reflection in that vector aligns them up to a sign. A reflection in
the target vector corrects the sign if needed.

Here is the required counting bound. For $h$ independent uniform vectors in a
nondegenerate space of dimension $D$, the probability of any given symmetric Gram
matrix is $q^{-a}(1+O(q^{a-D/2}))$, where $a=h(h+1)/2$. To see this, expand the
indicator of the specified Gram value in the $q^a$ additive characters on symmetric
matrices. In odd characteristic each nontrivial character corresponds to a nonzero
symmetric form on $h$ variables via the trace pairing. Diagonalizing this form and
the ambient form expresses its mean as a product of at least $D$ normalized nontrivial
quadratic sums, each of magnitude $q^{-1/2}$. The latter identity follows by squaring
the magnitude and changing variables to $x-y,x+y$. The trivial character contributes
$q^{-a}$ and the sum of the others has magnitude at most $q^{-D/2}$.

Before conditioning the frame, the component Gram matrices on $U_*$ and $U_*^\perp$
are independent, and their sum is the total Gram. The point-probability estimate
applies in dimensions $N,M-N,M$, all growing linearly in $n$. Conditional on total
Gram $I_h$, the first Gram thus has each point probability at most $(1+o(1))q^{-a}$
(multiply the two component probabilities and divide by the total probability).
For a specified diagonal there are $q^{a-h}$ choices of off-diagonal entries. The
probability of at most $m$ diagonal values among the first $h$ entries is therefore
at most $(1+o(1))q^m m^h q^{-h}$. This bound is uniform over image orbits. Each fixed
correction preserves the dense full-rank law, and the test skips degenerate images.
Taking $h$ arbitrarily large but fixed proves negligible dense acceptance even after
the union over the polynomial list. The test itself uses the whole diagonal and does
not need to choose $h$.

In particular the list may comprise products of any fixed number of elementary shears
with arbitrary locations and field coefficients. Conjugation by a signed permutation
sends an elementary shear to another one, so the shears may be interleaved with hidden
signed permutations. This covers a hidden permutation followed by local distortions
without having to recover the permutation.

### 3.5 A public shift and a hidden pairing

**Proposition 4 (dimension after a public shift).** Write $D=D_m$ and $b=\min(N,M-N)$.
Accept as structured when $\operatorname{rank}[\,Y\ \ DY\,]<N+b$. This polynomial-time
test accepts every structured input whose left change satisfies
$\operatorname{rank}_{\mathbb F_q}(DT-TD)<b$, uniformly in the right change. Dense
acceptance is $O(1/q)$ in §2.1 and is negligible if $2N\ne M$ for the fixed $k,m$.

**Proof.** Write $U_0=\operatorname{im}\bar A$ and $U=TU_0$. Since $DU_0=U_0$,
$DU\subseteq U+(DT-TD)U_0$. Thus $\dim(U+DU)\le N+\operatorname{rank}(DT-TD)$.

On dense inputs take $W=U$ if $2N\le M$ and $W=U^\perp$ otherwise. It is a uniform
$b$-space. Since $D$ is orthogonal, in either case the acceptance condition is
$W\cap DW\ne0$. Indeed in the first case a nontrivial intersection lowers the dimension
of the sum below $2N$, and in the second it is the orthogonal complement of $U+DU$.
For any line $J$ to lie in $W\cap DW$, $W$ must contain $J+D^{-1}J$. Let
$u_j=(q^j-1)/(q-1)$ and let $e_D$ be the number of eigenlines of $D$ over $\mathbb F_q$.
The required span has dimension one for those lines and two for all other lines. A
uniform $b$-space contains a given $i$-space with probability
$\prod_{j=0}^{i-1}(q^b-q^j)/(q^M-q^j)\le q^{-i(M-b)}$, by counting ordered independent
vectors. A union bound therefore gives dense acceptance at most
$e_D q^{-(M-b)}+(u_M-e_D)q^{-2(M-b)}$.

Each eigenvalue is a simple root of $x^n+1$ within one block, so $e_D=0$ if $d>1$
and $e_D=n u_m$ if $d=1$ (§2.4). The first term is negligible for fixed $m,k$.
The second is $O(q^{2b-M-1})$. This is $O(1/q)$ in the square sum case $2N=M$
and negligible when $2N\ne M$. ∎

For example, any product of $r$ elementary row shears satisfies
$\operatorname{rank}(T-I)\le r$ by telescoping the product, hence
$\operatorname{rank}(DT-TD)\le2r$. When $2r<b$ the locations and coefficients
may be entirely unknown. This includes admissible examples changing a linear number
of rows: use disjoint unit shears, whose direct sum and inverse both have operator norm
less than two. The rank criterion measures displacement from commuting with the public
shift, a standard notion in structured matrix theory. [[25]](https://www.sciencedirect.com/science/article/pii/0022247X79901240)

**Finite check.** At $n=2,q=5,m=2,k=1$, enumerate the 806 planes by their unique
two-row reduced echelon bases. Append the two shifted basis vectors and take the rank.
Exactly 38 planes give rank two, 288 give rank three and 480 give rank four. The
first count agrees with the invariant-space enumeration in §2.5. Proposition 4 also
accepts the middle group, whose intersection with its shift is one-dimensional.

**A hidden pairing.** Let $J=D_m^{n/2}$. Suppose $T^tT$ commutes with $J$ over the
integers. Then $Q=TJT^{-1}$ is an integral isometry, since $J^t(T^tT)J=T^tT$.
It is a signed permutation with $Q^2=-I$. Each of its coordinate cycles is therefore
a pair: a fixed signed coordinate would square to $+1$. The structured image is
$Q$-invariant. Its nonsingular projector commutes with $Q$ and has identical diagonal
values at each pair of coordinates. Accept on a singular Gram matrix or if the first
diagonal value occurs at least twice. Every such structured input passes. In the proof
of Proposition 3 use the match threshold one in place of $n-1$. Dense acceptance is
at most $\min\{1,(\gamma_q+(M-1)(\gamma_q+2/q))/p_{M,N}\}=O(n/q)$.

For $m=2$, one example is a shear from the second ring block to the first with diagonal
coefficients $c_i=c_{i+n/2}\in\{0,1\}$ for $1\le i\le n/2$. This shear commutes with
$J$ and has operator norm and inverse norm below two. Multiplying it on the left by
any hidden signed permutation preserves the hypothesis on $T^tT$. Thus an observer
can recognize a pairing even when its locations are secret and linearly many rows
have undergone a nonisometric change.

### 3.6 Dictionaries of inverse rows and columns

**Proposition 5.** Suppose a public polynomial-time enumerable set $\mathcal L$ of polynomial size contains each possible row of $T^{-1}$ modulo $q$, and a second such set $\mathcal R$ contains each possible column of $S^{-1}$. There is a deterministic polynomial-time matrix test with sure structured acceptance and negligible dense acceptance.

**Proof.** Fix an integer $h>b$ with $|\mathcal R|\le n^b$ eventually, and put $\ell=n/2$. For $n<2h$ accept. Otherwise enumerate ordered stacks $U,V$ of $h$ rows each from $\mathcal L$ with combined rank $2h$. For each pair, form the span of all concatenated vectors $(x,x')\in\mathcal R^2$ satisfying $UYx=VYx'$. Accept if its dimension is at least $\ell$. Each span is computed by elimination.

In the first output ring block take the true inverse rows at positions $0,2,\ldots,2h-2$ for $U$ and their immediate successors for $V$ (indices start at zero). For each even $j<n$ in the first input ring block take $x=S^{-1}e_j$ and $x'=S^{-1}e_{j+1}$. Simultaneously advancing a row and a column by one inside a multiplication block preserves the entry, including its sign. Thus the $\ell$ pairs satisfy the equation. Their first halves are independent.

For fixed retained stacks and unconditioned dense $Y$, $[UY\mid -VY]$ is uniform in $\mathbb F_q^{h\times 2N}$ by the combined row rank and independence of the columns of $Y$. Any fixed $\ell$ independent pairs lie in its kernel with probability $q^{-h\ell}$. A union bound over the stacks and pairs, followed by full-rank conditioning, gives dense acceptance at most

$$
\frac{|\mathcal L|^{2h}}{p_{M,N}}\left(\frac{|\mathcal R|^2}{q^h}\right)^\ell .
$$

This is negligible since $q>n^2$. ∎

In particular, constant-depth products of bounded-size invertible gates on both sides, with any intervening permutations, have inverse rows and columns of bounded support. Listing all supports and all field values supplies the two dictionaries. For polylogarithmic support on both sides, the lists grow to quasipolynomial size. Choosing a polylogarithmic $h$ larger than $\log_n|\mathcal R|$ then gives a quasipolynomial test by the same proof.

## 4. What the noisy target adds

### 4.1 What the target reveals

The public target constrains every candidate.
A signed permutation preserves the uniform law on $E=\{-1,0,1\}^M$, and Proposition 3
recognizes families of such keys from the matrix alone. Every other integral unimodular
left change alters the raw error law.

To see why the raw law changes, take a row of $T$ with at least two nonzero entries. Such
a row exists because a unimodular matrix with at most one nonzero entry per row is a signed
permutation. Fix the other error coordinates and absorb the signs of the two selected
coefficients into their uniform ternary inputs, leaving positive coefficients $a,b$.
The assignments $(-1,-1),(1,0)$ give row sums separated by $2a+b\ge3$. The disjoint
pair $(0,-1),(1,1)$ gives sums separated by $a+2b\ge3$. Each pair has at least one
assignment outside $[-1,1]$. Thus $\Pr[Te\notin E]\ge2/9$. A single unit shear attains
this bound. For sufficiently large $n$, $B_n\sqrt M<q/2$, so reduction modulo $q$
preserves the discrepancy in centered representatives.

What the target exposes depends on the public image $U=\operatorname{im}Y$. Write $\pi_U$
for reduction to the quotient $\mathbb F_q^M/U$. Given $Y$, the key and $e$, the uniform
secret makes $z$ uniform on the coset $Te+U$. The observer can compute $\pi_U(z)$, and
given that coset and $Y$ can sample a uniform representative by adding $Yv$ to any
representative for uniform $v\in\mathbb F_q^N$.

For a pointwise example, take $A$ with top block $I_k$ and all remaining rows zero. The
shear adding coordinate $N+1$ to coordinate 1 fixes the image pointwise and shifts each
error by a vector in that image. Both raw error laws therefore induce the same coset law
for this matrix. The projector test also accepts it, since the first $N$ diagonal entries
of its projector equal one. Such a zero lower block is atypical even if the top block is
allowed to vary. Before conditioning, the bottom $m-k$ ring rows vanish with probability
$q^{-nk(m-k)}$. Conditioning divides this upper bound by the full-rank probability, which
tends to one (§2.3). This example explains why a raw discrepancy need not be visible on
every individual matrix. We next quantify what happens under the actual sampler.

For the full transcript there are two requirements on a candidate family. First, its public
matrices must be computationally indistinguishable from dense full-rank matrices. Second, on its own
structured matrix distribution, $(Y,\pi_U(Te))$ must be computationally indistinguishable
from $(Y,\pi_U(e'))$ for fresh independent ternary $e'$. Here $T$ and $Y$ are drawn jointly
as in §2.3. Together the requirements are equivalent to hiding the full transcript. To see
this, insert an intermediate transcript with a structured $Y$ and a fresh target $Yv+e'$,
where $v$ is independent and uniform. Comparison with the dense branch reduces to the
matrix comparison by sampling this target. Comparison with the structured branch reduces
in both directions to the coset comparison by projection and uniform lifting.

**When matrix hiding suffices.** There is also a conditional answer for polynomial-time
observers with full access to the target. Fix the observer class as in §2.3. Suppose
first that the *unmasked*
rank-conditioned module samples $(A,\bar A s+e)$ are indistinguishable from $(A,w)$
for an independent uniform $w\in\mathbb F_q^M$, with precisely the ring, row count,
secret and error laws of §2.3. Suppose also that the dense ternary decision-LWE
experiment of §4.3 is hard for that class. Then for each candidate family the matrix-only
and full-transcript hiding properties are equivalent.

Indeed, sample the key independently and send a module challenge $(A,b)$ through
$(A,b)\mapsto(T\bar A S,Tb)$. On a uniform target, $Tw$ is uniform even given the
key and matrix. This replaces the structured target by independent uniform at the cost
of the unmasked module distinguishing advantage. Next change the structured matrix to
a dense one while retaining an independent uniform target, at the cost of the matrix
distinguishing advantage. Finally replace the uniform target by the dense LWE target.
The triangle inequality bounds the original advantage by the sum of these three
advantages. Projection onto $Y$ gives the converse without either assumption. Both
assumptions are parameter-specific. Neither is used in the unconditional query bound
of §4.5.

### 4.2 Ternary representatives and finite bounds

For the CRT factor degree $d$ of §2.4, define $R_n=(1+B_n)\sqrt M$ and

$$
a_n=n-\max\{j\in\{0,d,2d,\ldots,n\}:q^{2j}\le (R_n^2)^n\},\qquad
\eta_n=\min\{1,\,3^M q^{-(m-k)a_n}\}.
$$

**Proposition 6 (ternary representatives).** Let $p=\Pr_{\kappa,e}[Te\notin E]$. The
statistical distance between the two joint coset distributions in §4.1 lies in
$[p(1-\eta_n),p]$. For the parameters of §2.1, $a_n\ge(3/4-o(1))n$ and $\eta_n$ is
negligible. There is a family-independent deterministic test on one full transcript with
advantage at least $2/9-O(1/q)$ in time $3^{\min(N,\lceil M/2\rceil)}\operatorname{poly}(L)$.

**Proof.** Fix the key independently of the ring matrix and put $U_0=\operatorname{im}\bar A$.
For $e_0,e_1\in E$ a collision of $Te_0$ and $e_1$ in the public quotient is equivalent to
$w=e_0-T^{-1}e_1$ lying in $U_0$ modulo $q$. If $w$ is nonzero over the integers, choose
one nonzero block polynomial $f$ of its coefficients. It has degree less than $n$ and
coefficient norm at most $(1+B_n)\sqrt M$. Integer multiplication by $f$ modulo $x^n+1$
has nonzero determinant because $x^n+1$ is irreducible over the rationals. Its columns
are signed shifts of the same coefficient vector, so Hadamard's inequality bounds the
absolute determinant by $\|f\|_2^n$.

Let $s_0$ be the nullity of this multiplication matrix modulo $q$. In its integer Smith
normal form, exactly $s_0$ diagonal entries are divisible by $q$. Hence $q^{s_0}$ divides
the determinant and $s_0\le n\log_q R_n$. Its value is a multiple of $d$ because it sums the degrees of the
CRT factors on which $f$ vanishes. At least $a_n$ degrees therefore carry a nonzero
component of $w$. Since $q$ is between $n^2$ and $2n^2$ and $m$ is fixed,
$\log_q R_n=1/4+o(1)$, giving the asserted asymptotic lower bound on $a_n$.

Under full-rank conditioning the component images of $U_0$ are independent uniform
$k$-spaces in $\mathbb F_Q^m$, with $Q=q^d$ as in §2.5. Conditioning factors across
components, and every such image has the same number of ordered bases. A fixed nonzero
component vector belongs to its image with probability $(Q^k-1)/(Q^m-1)\le Q^{-(m-k)}$.
Multiplication over the components on which $w$ is nonzero bounds its collision probability
by $q^{-(m-k)a_n}$.
Now fix the drawn $e_0$ as well as the key. If $Te_0\notin E$, all $3^M$ choices of
$e_1\in E$ give nonzero integer differences. With probability at least $1-\eta_n$ over
$A$, no ternary representative exists. Averaging over the independent key and $e_0$ shows
that this public event has probability at least $p(1-\eta_n)$. Under fresh ternary error
its probability is zero. For the upper bound, the raw errors conditional on the key and $A$
are uniform on the equal-size integer sets $TE$ and $E$, at statistical distance
$\Pr_e[Te\notin E]$. Reduction, projection and forgetting the key cannot increase it.

Finally, accept as structured if the projector accepts or the coset of $z$ has no ternary
representative. In the dense branch a ternary representative always exists, so Proposition 3
bounds acceptance by $O(1/q)$. In the structured branch every isometric key passes the
projector, and every other key passes the second test with probability at least
$(2/9)(1-\eta_n)$. For the running time, choose $N$ independent rows $I$ of $Y$. Each
ternary choice on $I$ determines $v=Y_I^{-1}(z_I-e_I)$, with the remaining rows testing
whether $z-Yv\in E$. This costs $3^N\operatorname{poly}(L)$ time. Alternatively, split
the $M$ coordinates of a possible error in two and match their partial syndromes to
$\pi_U(z)$ in the quotient. Sorting the two lists gives deterministic time and space at
most $3^{\lceil M/2\rceil}\operatorname{poly}(L)$. When $M=2N$ the two time exponents
coincide. Splitting just the $N$ pivot errors leaves $M-N$ ternary constraints, so this
matching argument supplies no $3^{N/2}$ time bound. ∎

**Where the finite bounds apply.** The bound $\eta_n$ concerns the error actually drawn.
For a fixed key, the stronger event that *some pair* $Te_0\ne e_1$ collides, among all
$e_0,e_1\in E$, has probability at most $\min\{1,9^M q^{-(m-k)a_n}\}$ by the same proof.
For $k=1,m=2$, the table gives the exact degree bound and indicates when each estimate is
strictly below one. The maximum in the definition of $a_n$ uses only integer comparisons.

| $n$ | Least prime $q>n^2$ | Factor degree $d$ | Active degrees guaranteed, $a_n$ | Drawn error | All pairs |
| ---: | ---: | ---: | ---: | --- | --- |
| 2 | 5 | 1 | 0 | Vacuous | Vacuous |
| 4 | 17 | 1 | 0 | Vacuous | Vacuous |
| 8 | 67 | 4 | 0 | Vacuous | Vacuous |
| 16 | 257 | 1 | 2 | Vacuous | Vacuous |
| 32 | 1031 | 8 | 8 | Vacuous | Vacuous |
| 64 | 4099 | 32 | 32 | Below one | Vacuous |
| 128 | 16411 | 64 | 64 | Below one | Below one |
| 256 | 65537 | 1 | 83 | Below one | Vacuous |
| 512 | 262147 | 256 | 256 | Below one | Below one |

The reversal in the all-pairs column comes from rounding the possible nullity *down* to a
multiple of $d$. At $n=128$ the integer bound $j\le91$ rounds down to $64$, leaving at
least half the degrees active. At $n=256$ the factor degree is one, so every integer up
to $173$ is allowed by the bound. The guaranteed active fraction drops to $83/256$,
and the all-pairs estimate becomes vacuous again.

The drawn-error estimate is below one for every dyadic $n\ge64$, and the all-pairs estimate
for every dyadic $n\ge512$. The table checks both claims through $512$. In particular,
at $512$ the direct all-pairs bound is $9^{1024}/262147^{256}<2^{-1361}$. For the tail use
$q^{a_n}\ge(q/R_n)^n$ and $q/R_n>n^{3/2}/(\sqrt{2}(1+(\log_2 n+1)^2))$.
On doubling $n$ its numerator grows by $2\sqrt{2}$ and its denominator by a factor
of at most two. The lower bound barely exceeds $81$ at $512$
($8192/101$), but the tail starts at $1024$, where the bound already exceeds $189$.
Thus $q^{a_n}>81^n=9^M$ throughout the tail, which covers both estimates.

At $n=4,q=17,k=1,m=2$, a separate exact example uses a ring column with entries $1$ and
$3+x+7x^2+2x^3$ and the shear adding coordinate five to coordinate one. Enumerating all
$3^8$ errors gives statistical distance $2/9$ between the two coset laws at this matrix.
The example with zero lower block gives distance zero. Both values are compatible with
the vacuous ensemble bounds at that degree.

### 4.3 Relation to dense decision-LWE

For any integer lift $\tilde z$ of $z$, ternary feasibility is exactly the predicate
$\operatorname{dist}_\infty(\tilde z,\Lambda(\operatorname{im}Y))\le1$. This asks for
membership in a union of radius-one cubes. The usual bounded-distance decoding (BDD)
search problem promises a target close to the lattice relative to its minimum distance
and asks for a nearby lattice vector. Our predicate also takes inputs outside all the cubes.
Lattice-reduction methods offer ways to search for a witness. Establishing their running
time and success for this ensemble is a separate question. [[22]](https://doi.org/10.4230/LIPIcs.CCC.2020.36)

**Corollary 1 (conditional hardness of exact ternary feasibility).** Fix $k,m$ and an
observer class as in §2.3. Give the observer a uniform full-column-rank $Y$ and compare
the target $Yu+e'$ drawn as in the dense branch with an independent uniform target in
$\mathbb F_q^M$. Assume every observer in the class has negligible advantage in this
dense ternary decision-LWE experiment. Then no observer in the same class decides whether
$z\in\operatorname{im}Y+E$ with probability at least $2/3$ on every full-rank input
$(Y,z)$. This applies to uniform quantum polynomial time under the quantum hardness
assumption and to probabilistic polynomial time under its classical counterpart.

**Proof.** A ternary representative always exists for $Yu+e'$. For each fixed $Y$, at
most $q^N3^M$ targets admit one, so a uniform target is feasible with probability at most
$\rho_n=\min\{1,3^M/q^{M-N}\}$, negligible for §2.1. A decision algorithm with the stated
per-input guarantee would answer yes with probability at least $2/3$ on the LWE branch
and at most $1/3+2\rho_n/3$ on the uniform branch. The resulting constant advantage
contradicts the assumption. Conditioning on full rank changes either unconditioned dense
law by at most $1-p_{M,N}$, also negligible. ∎

The same counting argument covers a search algorithm that produces a verifiable ternary
representative with nonnegligible probability on dense LWE samples. On a uniform target
even an unbounded algorithm can produce one with probability at most $\rho_n$. Thus the
assumption rules out a general polynomial-time implementation of the feasibility step in
Proposition 6. The comparison in SHP uses a structured noisy transcript in place of the
uniform target. A matrix statistic, or a target statistic accurate only on those SHP
distributions, could still distinguish them efficiently. The distinguishing tests in §§2–4 use no decision-LWE hardness assumption.

### 4.4 A full-transcript test with negligible error

**Theorem 1.** There is a single deterministic test using only the public parameters and one transcript that has negligible error in each branch, uniformly over all admissible families. It runs in $3^{\min(N,\lceil M/2\rceil)}\operatorname{poly}(L)$ bit operations. Using the bounded-secret search theorem of Lin and Vasudevan [23], a randomized test achieves the same two error guarantees in worst-case time $2^{O(n/\ln\ln n)}$.

**Proof.** Call a row of $T$ a unit row if it equals a signed coordinate vector, and let $u$ count the other rows. A row of a unimodular integer matrix is primitive. Thus every nonunit row contains at least two nonzero entries. Choose

$$
s=\left\lceil B_n^4(\log_2 n)^2\right\rceil,\qquad h=\left\lceil(\log_2 n)^{16}\right\rceil .
$$

We use a single test for all $u$. It accepts as structured if either of two events occurs. The matrix admits one of the corrections below, or the target coset has no ternary representative. The proof analyzes which event is effective for each key.

*Many nonunit rows.* By Lemma 1 a row meets, in its support, at most $B_n^4$ rows including itself. Greedy selection therefore gives at least $u/B_n^4$ nonunit rows with pairwise disjoint supports. Their outputs on independent ternary inputs are independent. The two-pair calculation of §4.1 applies to each, so

$$
\Pr_e[Te\in E]\le (7/9)^{u/B_n^4}.
$$

If $u>s$, this is negligible. Conditional on the key and an error outside the cube after transformation, Proposition 6 bounds the probability of *any* ternary lift by $\eta_n$. Thus with overwhelming probability over $e,A$ the second event occurs, uniformly for these keys.

*Few nonunit rows.* Unit rows occupy distinct columns by invertibility. Complete them to a signed permutation $P$ by matching the remaining rows and columns. Then $V=TP^{-1}$ equals the identity except on at most $s$ rows. Right multiplication by $P^{-1}$ preserves the entry and support bounds of Lemma 1. Enumerate subsets of at most $\min(s,M)$ row positions and use the encodings of Lemma 2 in those rows, filling all other rows from the identity. Retain all $V$ invertible modulo $q$. The number of trials is at most

$$
K_n=(s+1)\bigl(M(1+2MB_n)^{b_n}\bigr)^s,\qquad
\log_2 K_n=O((\log n)^{15}).
$$

For each correction run the image test in Appendix A on $J=V^{-1}Y$. At the true correction $\operatorname{im}J=P\operatorname{im}\bar A$, which is invariant under $P D_m P^{-1}$. The appendix proves sure acceptance even for singular Gram matrices. It also bounds the dense probability of acceptance after *all* $K_n$ trials by a negligible function. Each fixed correction preserves the full-rank uniform law. The matrix stage takes $K_n q^{h^2}\operatorname{poly}(L)=2^{(\log n)^{O(1)}}$ time.

*Exact target test.* Use either enumeration from Proposition 6. Every dense transcript has a ternary representative. A structured transcript with $u\le s$ passes the matrix test, and with $u>s$ its probability of having a ternary representative is negligible. Combining the events proves the deterministic claim, since the quasipolynomial matrix stage is asymptotically cheaper than either enumeration for fixed $k,m$.

*Faster randomized target test.* Replace enumeration by a search for a verifiable residual. If no search returns a vector $v$ satisfying $z-Yv\in E\bmod q$ on **all** rows, accept as structured. If the coset has no ternary representative, this rule is always correct. Only the dense-branch failure probability needs a new bound.

Work first with independent uniform dense matrix entries. Reserve $N+\lceil\log_2 n\rceil$ rows. Their failure to span the domain dual has probability at most $q^{-\lceil\log_2 n\rceil}/(q-1)$ by the rank product. On success, choose $N$ independent rows $R$ by a fixed rule using only the reserved matrix. Condition on that entire matrix and fix the original matrix-independent secret and error $e'$. Split the remaining rows into disjoint groups $I$ of size $d_*=\lceil 2N/\ln\ln q\rceil$, discarding the remainder. For each group form

$$
B_I=Y_I Y_R^{-1},\qquad c_I=z_I-B_I z_R=B_I(-e'_R)+e'_I .
$$

The $B_I$ are independent uniform matrices under the conditioning. Each group has a fixed bounded secret and a fixed bounded error, with both coordinate bounds one. As $q=N^{2+o(1)}$, the constant 2 in $d_*$ meets the theorem's sample condition, and $d_*\le N$ eventually. Both group size and timeout exponent below can be rounded from rational approximations with additive error at most one. For example, the sample condition still holds with constant $3/2$. There are $\Theta(\ln\ln q)$ groups because $M/N=m/k>1$ is fixed.

Use fresh search randomness for each group. Propositions 2.7 and 2.8 of the October 2026 preprint [23] give failure or incorrect bounded-secret recovery at most $9N^{-3}$, with expected work $2^{(1/2+o(1))N/\ln\ln q}$ for the bounded search. Cap each run at $2^{\lceil N/\ln\ln q\rceil}$ steps. Markov's inequality gives an additional timeout probability $2^{-(1/2-o(1))N/\ln\ln q}$. A correct answer $w=-e'_R$ yields the original secret by $v=Y_R^{-1}(z_R+w)$. Verify all proposed answers on the original rows. Failure to find a valid answer implies every group failed to recover the true $w$. Those local failures are independent conditional on the fixed data, even though verification uses shared rows. The probability is at most $(O(1/N))^{\Omega(\ln\ln q)}$, negligible. Add the reserve failure and divide by $p_{M,N}$ to pass to the dense law of §2.3. All time caps hold on arbitrary inputs. For the finitely many small sizes without enough rows use the exact test. This proves the randomized bound. ∎ [[23, §§2.4–2.5]](https://arxiv.org/html/2610.13043v1#S2.SS5)

The deterministic bound uses only the arguments in this note. The faster bound uses the stated average-case guarantee for dense samples from [23]. Its amplification consumes disjoint rows from the one public matrix. Neither guarantee supplies a polynomial-time observer.

### 4.5 How many target coordinates can reveal information?

**Proposition 7 (local target observations).** Put $b_0=\log_2 n$ and
$s_n=\lfloor n/(b_0 B_n^2)\rfloor$. With overwhelming probability over $Y$ in either
branch, every set of at most $s_n$ rows is independent. For such a $Y$, any choice of
at most $s_n$ coordinates of $z$ is jointly uniform conditional on $Y$.

In particular, an observer given all of $Y$ and at most $s_n$ adaptive classical reads
of entries of $z$ can be simulated, up to negligible error in either branch, by a
matrix-only observer. The same holds for at most $\lfloor s_n/2\rfloor$ quantum queries
to a target-entry value oracle. The ordinary experiment gives the full target and
permits reading all of it in polynomial time.

**Proof.** Write $\mathrm{wt}$ for the number of nonzero coefficient entries. We first
bound the probability of a nonzero $w\in\ker\bar A^t$ of weight at most $n/b_0$ before
rank conditioning. View $w$ as $m$ ring elements $w_i$. They generate an ideal $I$ in
$R_q$ of coefficient dimension $r>0$. For a uniform column of the ring matrix, its
contribution to $\bar A^t w$ is $\sum_i a_i^* w_i$, where $a^*(x)=a(x^{-1})$ in $R_q$.
Indeed $\Phi^t=\Phi^{-1}$. This is a uniform element of $I$, since the map is linear
onto $I$ and $a\mapsto a^*$ is bijective. The $k$ columns are independent, so each
fixed $w$ is annihilated with probability $q^{-kr}$.

The signed shifts of any nonzero $w_i$ cover all $n$ coordinate positions. A basis of
their span consisting of shifts must also cover those positions and has at most $r$
members. Consequently $n\le r\,\mathrm{wt}(w_i)\le r n/b_0$, giving $r\ge b_0$.
There are at most $n^r$ ideals of dimension $r$: in the CRT decomposition an ideal
selects $r/d$ of the $n/d$ field components if $d$ divides $r$.

For a fixed $I=(g)$ the monic divisor $g$ of $x^n+1$ has degree $n-r$ and nonzero
constant term. Each element of $I$ is uniquely $gh$ with $\deg h<r$, and its first
$r$ coefficients determine $h$ by triangular substitution. Multiplication by $x$ is
invertible, so a specified cyclic window of $r$ coefficients likewise determines each
element, including the known wraparound signs. Average a common window over all $n$
starting positions in the $m$ blocks of $w$. For some start it contains at most
$r\,\mathrm{wt}(w)/n\le r/b_0$ nonzeros. The start, the support in the $mr$ positions,
and the values there identify $w$. Hence there are at most $n\,2^{mr}q^{r/b_0}$
candidates for this ideal. Summing over ideals of each dimension bounds the failure
probability by

$$
n\sum_{r\ge b_0}^{n} n^r\,2^{mr}q^{r/b_0}q^{-kr}
\ \le\ n\sum_{r\ge b_0}^{n}q^{-r/4}.
$$

For the inequality use $n\le q^{1/2}$, $k\ge1$, and, eventually,
$2^m\le q^{1/8}$ and $1/b_0\le1/8$. The result is negligible. Conditioning on full
column rank divides this upper bound by a probability tending to one.

If $a\ne0$ has at most $s_n$ nonzero coordinates, $w=T^ta$ modulo $q$ is nonzero
and has weight at most $B_n^2s_n\le n/b_0$ by Lemma 1. Thus on the good event
$Y^ta=S^t\bar A^t w\ne0$. For a dense unconditioned matrix, the corresponding
union bound is $2^M q^{s_n-N}$, also negligible after full-rank conditioning.
This proves row independence.

For any selected coordinates, those rows send the uniform secret onto the entire
coordinate space. This remains true given the key, matrix and error, so adding the
error leaves the marginal uniform. A matrix-only simulator samples an independent
uniform target. On a good matrix every transcript of adaptive classical reads has
the same probability with this replacement, since it specifies at most $s_n$ distinct
entries. For a quantum value oracle $|i,b\rangle\mapsto |i,b+z_i\bmod q\rangle$, each
query matrix entry is linear in indicators $\mathbf1_{\{z_i=a\}}$. After $h$ queries
the amplitudes have degree at most $h$ in these indicators and acceptance has degree
at most $2h$. All such monomials have identical expectations when $2h\le s_n$.
The simulator uses polynomial work to store and query the sampled vector. Averaging over
$Y$ costs at most the bad-matrix probability in each branch. ∎ [[26]](https://arxiv.org/abs/quant-ph/9802049)

The cyclic windows in the proof are balanced information sets: each determines the
ideal element and each coordinate occurs in the same number of windows. Fan and Lin
use this principle to bound low-weight words in balanced codes and their products.
Here the resulting dual-distance estimate is transported through the sparse left change
and used to bound target observations. [[27]](https://arxiv.org/pdf/1306.5377#page=4)

## 5. What would count as recovering the structure?

### 5.1 A public witness for a compatible presentation

Fix the candidate family of §2.2. In the **presentation-recovery experiment**, the challenger
draws a structured transcript exactly as in §2.3. The observer wins by returning any key
string $\kappa'$ of the specified length such that every $n\times n$ block of
$T_{\kappa'}^{-1}Y S_{\kappa'}^{-1}$ belongs to $C$. The verifier derives the two transforms
from that string and checks the blocks. It can materialize all columns using polynomially many
applications of the public algorithms. The actual key always satisfies the relation. Multiple
keys can be valid. A verifying key and the recovered ring coefficients permit fast evaluation
of the matrix. The recovery algorithm may use the full transcript. For fixed $(k,m)$,
SHP-B requires a polynomial-time observer for each admissible family that wins this
experiment with nonnegligible probability. It concerns a compatible presentation.
The witness is a family key. Recovery of the actual planted action is defined separately in §5.2.

For a full-column-rank $Y$, existence of a verifying key is equivalent to membership in
$\mathcal S_n$ from §2.3. Indeed, the verified blocks specify a ring matrix $A$, and its
coefficient matrix has full column rank because both coordinate changes are invertible.
This $A$ and the verifying key therefore generate $Y$ with positive probability.

**Proposition 8.** If a polynomial-time presentation-recovery algorithm wins with
probability $\varepsilon_n$ in the structured branch, a polynomial-time test distinguishes
the full transcripts with advantage at least $\varepsilon_n-\delta_n$, where $\delta_n$
is the dense support bound in §2.3.

**Proof.** Run the recovery algorithm on the transcript and accept if its answer passes
the public verifier. Its structured acceptance probability is $\varepsilon_n$. Dense
acceptance requires $Y\in\mathcal S_n$, an event of probability at most $\delta_n$.
The same argument applies to a quantum recovery algorithm returning a classical witness. ∎

**Theorem 2 (family keys and one-way functions).** Fix $k,m$ and one observer class
from §2.3. SHP-B fails for some admissible family if and only if a one-way function
family exists against that class. In particular, a positive answer to SHP-A requires
such one-way functions, by Proposition 8.

Here a one-way function family $f_t$ is deterministically computable in classical
polynomial time. At public security parameter $t$, its input and output bit lengths are
polynomially bounded and polynomial-time computable. On $f_t(K)$ for a uniform input $K$,
every uniform observer in the specified class has negligible probability of returning
any same-length preimage. We use dyadic security parameters as in §2.1. This gives
the usual indexing convention as well: restrict an all-parameter family to powers of
two, or extend a dyadic family by using the preceding power of two. In the latter
direction an inverter at dyadic $t$ may choose a public parameter uniformly in
$[t,2t)$, losing at most a factor $t$ in success on any subsequence. [[24]](https://drops.dagstuhl.de/storage/00lipics/lipics-vol374-icalp2026/html/LIPIcs.ICALP.2026.143/LIPIcs.ICALP.2026.143.html)

**Proof, from failed recovery to one-wayness.** For the family witnessing failure, define
a deterministic function $G_n$ on a uniform key and a fixed polynomial number of sampler
bits. Its output is the encoding of $Y=T_\kappa\bar A S_\kappa$. Use a capped version of
the sampler in §2.3: generate $n$ trial ring matrices, select the first full-rank one and
use the matrix with $I_k$ on top and zeros below as fallback. Each coefficient can be
obtained by reducing $\lceil\log_2 q\rceil+n$ random bits modulo $q$, at distance at most
$2^{-n}$ from uniform. A union bound over all coefficients and the full-rank estimate
in §2.3 make the resulting law negligibly close to the structured matrix law.
Every bit string, including one taking the fallback, yields a full-rank ring map.
Any preimage of $Y$ supplies a key accepted by the verifier. An inverter successful
with nonnegligible probability for $G_n$ would therefore win recovery with nonnegligible
probability on real transcripts using $Y$ alone. This makes $G_n$ one-way.

**Proof, from one-wayness to failed recovery.** Let $f_t$ be one-way. Pick a fixed integer
$c$ large enough that its evaluation time and input and output lengths are $O(t^{c-1})$.
For $n=2^\ell$ use $t=2^{\lfloor\ell/c\rfloor}$. Then $t^c\le n<2^c t^c$, so evaluation
fits the preparation budget, and its output $y=f_t(\kappa)$ fits in $n-1$ bits for all
sufficiently large $n$. Use identity changes at the finitely many smaller sizes. Set
$T=I_M$ and take $S_y$ diagonal. In the first $n$-coordinate block its first entry is
one and its next $|y|$ entries are $(-1)^{y_i}$. Set every other diagonal entry to one.
Applying the prepared signs or their inverse costs quasilinear time and space.

A candidate key with output $y'$ verifies exactly when $y'=y$. Indeed verification
makes $\bar A S_y S_{y'}^{-1}$ ring-linear. Intertwining with $D_m$ and using injectivity
of $\bar A$ shows that $S_y S_{y'}^{-1}$ commutes with $D_k$. A diagonal map commuting
with a negacyclic shift is constant on each cycle. The first entry of the tagged block
is fixed, hence all ratios there equal one. Since $q$ is odd, this determines the bits.
Conversely any preimage of $y$ verifies.

Given $y$ alone, an inverter can sample the full transcript using $S_y$, fresh $A$, and
$z=Yv+e$ for uniform $v$ and fresh ternary $e$. The capped sampling convention costs
negligible statistical error. At security parameter $t$ choose uniformly one of the
$c$ possible dimensions $n=2^j t^c$, $0\le j<c$. Nonnegligible recovery on an infinite
subsequence would give nonnegligible inversion on the corresponding subsequence of $t$,
since these dimensions are polynomially related and the selection costs only a constant
factor. This proves failure of SHP-B for the constructed family. ∎

The specific dense decision-LWE assumption in §4.3 is already sufficient for this
separation. Map a fixed-length random tape to a dense ternary LWE transcript, using
the same capped-sampling convention with valid fallbacks. Any preimage supplies a
verifiable ternary residual. The counting argument in Corollary 1 turns nonnegligible
inversion into a dense decision-LWE distinguisher, so the sampler is one-way under
that assumption.

The actual coordinates in the diagonal example are easy to recover. Within each ring-column
block of $Y$, column $j+1$ equals the known shift $D_m^j$ applied to its first column,
multiplied by its diagonal sign ($0\le j<n$). The first column is nonzero by full rank,
so one nonzero entry determines the sign. This recovers $S_y$ and then $\bar A=YS_y^{-1}$.
For $n=2,q=5,k=1,m=2$, replace the function by the parity of a two-bit key to check the
verifier. The 576 full-rank ring columns, four generating keys and four candidate keys
give 9,216 trials. Exactly 4,608 verify, including 2,304 with a different generating key.
This checks the witness relation. One-wayness is an asymptotic assumption.

**Recovery of fast coordinates without a family key.** On the same structured input
one can instead ask for a factorization $Y=V\bar B W$. The output gives the ring entries
of $B$, sparse descriptions of an integral unimodular $V$ and its inverse satisfying
the norm bounds in §2.2, and descriptions implementing mutually inverse linear maps
$W,W^{-1}$ over $\mathbb F_q$. For each family fix a public resource bound
$C n(\log_2(2n))^c$ with constants $C,c$ before sampling. It bounds total description
length, working space and time per application of either coordinate change in either
direction. Correctness requires the declared linear maps to work on every input. The
owner's prepared state and algorithms give one such description. The sign recovery above
solves this task on the separating family.

This version also implies recognition without having to verify arbitrary programs on
all vectors. On a claimed factorization, use only its proposed $V$. Check the row bound
and entry magnitudes from Lemma 1, invertibility modulo $q$, and invariance of
$\operatorname{im}(V^{-1}Y)$ under $D_m$. A correct factorization passes. On dense
inputs even the existence of a passing $V$ has probability at most $H_n\alpha_n$ by
Proposition 1. Thus recovery with probability $\varepsilon_n$ gives advantage at least
$\varepsilon_n-H_n\alpha_n$. Whether every family admits this form of recovery remains open.

### 5.2 A planted algebra and a noisy target

A different recovery goal asks for the ring action itself. It has a well-defined type on
rectangular inputs. For each $a\in R_q$, the planted pair in the two public coordinate spaces is

$$
X_s(a)=S^{-1}(I_k\otimes M_a)S,\qquad
X_t(a)=T(I_m\otimes M_a)T^{-1},\qquad X_t(a)Y=Y X_s(a).
$$

A public input $v$ enters private coordinates as $Sv$, while a private output $w$ enters
public coordinates as $Tw$. Transporting multiplication in these two directions accounts for
the opposite conjugations. Substitution of $Y=T\bar A S$ then reduces $X_t(a)Y=YX_s(a)$
to ring linearity of $A$.

For a precise **planted-action recovery** game, give the observer a structured transcript.
Ask for $n$ pairs of matrices whose span in
$\mathrm{Mat}_N(\mathbb F_q)\oplus\mathrm{Mat}_M(\mathbb F_q)$ equals the span of the planted
pairs for $a=1,x,\ldots,x^{n-1}$. A challenger holding the key verifies equality of spans by
linear algebra. This test permits a change of generators. The noise enters only through $z$
and the restriction on the transformations. In this sense the game specifies a noisy
hidden-commutant question.

The compatibility equation alone would give a vacuous public verification rule. Given *any*
injective $Y$, choose a regular rank-$k$ module action on its domain. Transport that action to
the image through $Y$, then extend it using a rank-$(m-k)$ module action on a complement.
This produces compatible pairs of the desired abstract type even in the dense branch.
Equality to the planted span and recovery of a key accepted by the public verifier are
different requirements. Proposition 8 concerns the public verifier. If the planted
target action is known, recovery of the paired span is immediate. For any left inverse
$L$ of $Y$, its partner is $X_s(a)=L X_t(a)Y$. Applying this to a basis of the target
action recovers the whole planted span in polynomial time.

A third experiment could ask for $S^{-1}s$, the secret in the public noisy equations.
Neither a positive origin test nor a basis of a planted algebra is an output for that
experiment. To compare solution costs one would need a solver, a success threshold and a
reduction preserving the specified secret and error laws. The decision problem above assumes
no asymptotic separation between the costs of plain and module-LWE.

## 6. Searching for an SHP-A family

### 6.1 What a candidate must hide

We tested the smallest rectangular case, $k=1,m=2$. There are three distinct objects an observer can exploit. First, the column space $U=T\operatorname{im}\bar A$ is public, for example through a canonical echelon basis. Second, the transmitted matrix specifies an ordered basis of $U$. An independent uniform $G\in GL_N(\mathbb F_q)$ makes $T\bar A G$ an exactly uniform ordered basis given $U$, since each basis corresponds to one $G$ for fixed $T\bar A$. This provides an ideal reference. For independent left and right keys, computational indistinguishability of $S$ from $G$ would suffice for the basis replacement, since a reduction can sample $T,A$ itself. A direct basis argument could use a weaker property of $S$. Third, the target requires the coset comparison of §4.1. Under the two specific decision assumptions there, matrix hiding suffices. Without them, the target is part of the proof obligation.

### 6.2 Twenty-four admissible families

All schedules below are defined for every dyadic degree. A left layer draws an ordering of the $2n$ sample coordinates, makes disjoint ordered pairs of consecutive positions, and chooses an independent sign $\epsilon$ per pair. Its two possible gate types are

$$
U_\epsilon=\begin{pmatrix}1&\epsilon\\0&1\end{pmatrix},\qquad
F_\epsilon=\begin{pmatrix}1&\epsilon\\\epsilon&2\end{pmatrix}.
$$

Each determinant is one. The gate and its inverse have operator norm $(1+\sqrt5)/2<2$ for $U$, and $(3+\sqrt5)/2<3$ for $F$. Disjoint gates cost the maximum norm, and successive layers cost at most the product. Every schedule ends with an independently keyed signed permutation.

| Left schedule | Layers before the signed permutation |
| --- | --- |
| P | None |
| U1, F1 | One layer of the indicated type |
| Ucap, Fcap | As many layers of that type as fit in the product bound $2^j\le B_n$ or $3^j\le B_n$ |
| mix | Alternate $U,F$, beginning with $U$, stopping before the first factor that would exceed $B_n$ |

The four right schedules are **sign**, **thin**, **B1** and **B2**. The first is a signed permutation. Each of the other three first permutes the column positions and applies invertible two-column gates. A gate updates $x\gets x+a y$, then $y\gets y+b x$ using the updated $x$. The thin schedule pairs adjacent positions once. B1 uses the strides $1,2,4,\ldots,n/2$, pairing a position whose stride bit is zero with the position obtained by setting that bit. B2 performs two such passes, each with a fresh ordering and gates. A final fresh permutation and nonzero column scalings complete these three schedules.

An ordering sorts fresh fixed-width byte strings with ties broken by position. The width is $\lceil(\log_2(2n))^2/8\rceil$ bytes. Each field gate value reduces a fresh word of the same width modulo $q$, and a scaling is one plus a word reduced modulo $q-1$. Signs use independent fair bits. These rules specify uniform binary keys of fixed length, including their induced small biases. The left key, right key and original ring sample are independent. Inverses undo the operations in reverse order. Sorting priorities and applying the $O(\log n)$ right stages and $O(\log\log n)$ left layers cost quasilinear bit time and space. The left norm budget holds for every key. An additional right schedule, **GL**, samples an exactly uniform invertible matrix for comparison. Its full matrix takes quadratic storage.

We selected Fcap/B2 and mix/B2 for closer study because Fcap updates both rows of each pair, while mix permits more layers within the same product bound at some degrees. Both schedules grow with the degree. Section 6.4 gives the reason for choosing a second right pass.

### 6.3 What the public tests measured

We crossed the six left schedules with the four admissible right schedules. Six GL comparisons and a separately generated dense branch give controls. A trial uses a newly sampled full-rank ring matrix and key for each distribution. Shared base matrices and shared partial keys across cells enable paired comparisons. Counts across cells are dependent. Appendix B specifies the deterministic random streams, independent labels for a pilot and holdout, all observers, and commands for recreating the tables.

Four observers use only the image. They measure the dimension after shifting (Proposition 4), the projector event of Proposition 3, at least one further occurrence of the first projector diagonal entry, and at most two distinct diagonal entries for a nonsingular Gram matrix. The two repetition tests accept when the Gram matrix is singular. Two other observers read the transmitted basis. One counts occurrences of field entries up to sign and tests the largest bucket against a threshold. The threshold is chosen so that a union bound over sign buckets with binomial upper tails for $MN$ trials of probability $2/q$, divided by $p_{M,N}$, is at most one percent. The other accepts if two distinct rows have identical multisets of entries up to individual signs.

Each table entry below gives hits in the order **dense / Fcap with B2 / mix with B2**. The first four rows use the holdout stream. Larger degrees use separate streams and fewer trials. The table displays the first three image statistics. The fourth, at most two diagonal values, is included in the output of Appendix B. All four are invariant under a right change of basis for a fixed image. The last two columns measure the transmitted basis.

| $n$ | Trials per branch | Shift rank | Projector | First entry repeated | Largest bucket | Equal row multisets |
| ---: | ---: | --- | --- | --- | --- | --- |
| 4 | 256 | 19 / 9 / 19 | 22 / 18 / 17 | 109 / 104 / 109 | 1 / 2 / 1 | 21 / 21 / 20 |
| 8 | 256 | 4 / 6 / 5 | 3 / 5 / 6 | 60 / 49 / 61 | 1 / 0 / 4 | 0 / 0 / 0 |
| 16 | 256 | 2 / 1 / 0 | 3 / 2 / 2 | 29 / 39 / 34 | 6 / 4 / 2 | 0 / 0 / 0 |
| 32 | 256 | 0 / 0 / 1 | 0 / 0 / 1 | 14 / 19 / 22 | 0 / 2 / 3 | 0 / 0 / 0 |
| 64 | 128 | 0 / 0 / 0 | 0 / 0 / 0 | 6 / 1 / 1 | 1 / 3 / 0 | 0 / 0 / 0 |
| 128 | 64 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 1 / 2 | 1 / 0 / 0 | 0 / 0 / 0 |
| 256 | 16 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 / 0 | 0 / 0 / 0 |

At $n=32$ the projector accepted all 256 signed-permutation controls and zero of 256 dense inputs. The largest-bucket and equal-row tests each accepted all 256 U1/sign inputs and zero of 256 F1/thin inputs. Yet Proposition 5 excludes F1/thin in polynomial time. This control demonstrates the limits of interpreting small counts. For a prespecified event, zero hits in 256 independent trials would give a one-sided 95% binomial upper limit of $1-0.05^{1/256}\simeq1.16\%$. Sixteen trials give $17.1\%$. Neither calculation controls other observers or other degrees.

The target test counts cosets **without** a ternary representative. At these small degrees the observer enumerates every ternary choice on a set of pivot rows and checks the remaining rows. For this event the experiment may use $Te$ as its representative, since adding a secret multiple of $Y$ preserves the coset.

| $n$ | Trials | Dense | P | U1 | Ucap | F1 | Fcap | mix |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 256 | 0 | 0 | 142 | 210 | 210 | 230 | 227 |
| 8 | 64 | 0 | 0 | 50 | 64 | 61 | 64 | 64 |

**Corollary 2 (target cosets for the two selected families).** For Fcap/B2 and mix/B2, the structured target coset has no ternary representative with overwhelming probability. In the dense branch it always has one. The claim holds with any invertible right schedule for either of these left schedules.

**Proof.** Each left schedule uses at least one layer. Fix all preceding layers and the final layer's matching. In a pair let $v,w$ be the two current rows. They are nonzero integer rows of a unimodular matrix. The first output row in either gate is $v+\epsilon w$, and

$$
\|v+w\|_2^2+\|v-w\|_2^2=2(\|v\|_2^2+\|w\|_2^2)\ge4 .
$$

At least one sign gives a nonunit row. The signs in the $M/2$ pairs are independent, so except with probability $\exp(-\Omega(M))$ at least $M/8$ first rows are nonunit, by a binomial lower-tail bound. The final signed permutation preserves their count. The disjoint-support estimate in Theorem 1 and the collision estimate of Proposition 6 bound the probability of a ternary representative by $\exp(-\Omega(M))+(7/9)^{M/(8B_n^4)}+\eta_n$, which is negligible. ∎

This proof also applies to the single-layer and other capped nonempty schedules above. It explains a signal that the matrix measurements alone do not quantify. Exact membership in these cosets is a computational question (Corollary 1).

### 6.4 A diagnostic for the private basis change

B1 fails the proposed hybrid that compares the right map itself to a uniform invertible matrix. Fix two input coordinates paired in its first gate. Immediately after that gate their two coefficients in any column are zero or lie on one of two lines in $\mathbb F_q^2$. Every subsequent stage combines positions with the same low-order bit, so each parity class retains its own line. The final permutation and scalings preserve the two-line property. Test all pairs of rows of the separately supplied $S$ for this property. On a uniform $G\in GL_n(\mathbb F_q)$ the probability is at most $\binom{n}{2}(q+1)^2(2/q)^n/p_{n,n}$: choose the rows and lines, test all columns before rank conditioning, then divide by $p_{n,n}$.

At each of $n=8,16,32$ this diagnostic hit 64 of 64 B1 keys and zero of 64 B2 or GL keys. At $n=32$, for B1 and B2 the median maximum column weight of $S^{-1}$ was 32. For both, the median of the minimum over $1\le j<n$ of the maximum column weight of $S^{-1}\Phi^j S$ was also 32. Density alone misses B1's exact constraint. An SHP observer receives only $T\bar A S$ and the target. An efficient test on a separately supplied $S$ therefore excludes a proof via the standalone hybrid for B1. It leaves open whether that feature can be detected through the public product.

## 7. Relation to earlier problems

**Trapdoored matrices.** Vaikuntanathan and Zamir construct matrix distributions with
conditional pseudorandomness and fast multiplication given a trapdoor. Their McEliece-based
construction uses a permuted and scrambled code generator. Benhamouda et al. give a related
construction from dual Ring-LPN with a quasi-cyclic factor and a sparse factor. SHP starts
from a full-rank random module matrix, restricts the integer norms on the sample side, and
publishes the transformed noisy target together with the matrix. Proposition 3 uses the
geometry of the image, while Proposition 6 also uses the target. [[17]](https://arxiv.org/html/2502.13065v2#S4)
· [[18]](https://doi.org/10.1145/3719027.3765194)

Hhan and Lee give a conditional construction with fast forward and inverse actions over a fixed finite field. Applying it to the right change in §6.1 would require a transfer to the growing prime field, the every-key cost bound and the intended observer class. Even such a transfer for the basis would leave the masked image distribution to analyze. [[28, Theorem 2.17]](https://arxiv.org/html/2610.01848v1#S2.SS5)

**Hiding a structured code or lattice.** McEliece already used a private change of generator
basis and a coordinate permutation to hide a code with efficient private decoding. In our
column convention these correspond to right and left changes. Here the private operation
under study is fast matrix application, the errors are integral and measured in Euclidean norm, and the
reference ensemble is a dense noisy linear system. The matrix-only view is especially close
to recognizing a linear code that has a prescribed cyclic symmetry in unknown coordinates.
[[6]](https://ntrs.nasa.gov/api/citations/19780016269/downloads/19780016269.pdf#page=123)

After interleaving the $m$ coefficient blocks, the original $D_m$-invariant images are
$(-1,m)$-quasi-twisted codes of length $mn$. Their constituent-code decomposition gives
the CRT description used in §2.5. Proposition 1 applies that description at fixed total
dimension to bound dense false positives after enumerating possible sample changes.
Sparse nonpermutation masks also occur in QC-LDPC variants of McEliece. There the mask's
weight bounds the Hamming error amplification that the decoder must handle. Here both
directions of the coordinate change have
bounded Euclidean operator norm. [[19]](https://doi.org/10.1016/j.ffa.2011.08.001)
· [[20]](https://doi.org/10.3934/amc.2024038) · [[21]](https://arxiv.org/abs/1109.5827)

Ding and Lindner studied identification of ideal lattices from a basis and explicitly discussed
extension to isometry classes. Cheng, Feng and Pan corrected a recognition test in fixed
coefficient coordinates and characterized the polynomial rings in which the input lattice
embeds as an ideal. Ducas and van Woerden defined average-case search and distinguish versions
of lattice isomorphism, including a game sampling presentations of two reference classes.
Our input is a random finite module map with a noisy target. Its hidden short left change may
also distort the Euclidean metric. These distinctions specify the overlap more precisely than
treating SHP as general lattice isomorphism. [[7]](https://eprint.iacr.org/2007/322.pdf#page=8)
· [[8]](https://doi.org/10.1145/3666000.3669688) · [[9]](https://wesselvanwoerden.com/publication/ducas-2021-lattice/LIP.pdf)

**Hiding a presentation of multiplication.** The Finite Field Isomorphism Problem studies the
images of short elements under a hidden isomorphism, while the arithmetic of the public field
remains available. Its decision and search variants have different known algorithms. In
Middle-Product LWE, hardness reductions from several polynomial rings lead to one problem
defined using truncated convolution. Peikert and Pepin express that operation as a bilinear
tensor. The public operation in that setting remains explicitly structured. SHP instead fixes
one ring family and changes the coordinates of the input and output of a sampled linear map.
[[10]](https://eprint.iacr.org/2017/548) · [[11]](https://eprint.iacr.org/2022/998)
· [[12]](https://eprint.iacr.org/2017/628) · [[13]](https://web.eecs.umich.edu/~cpeikert/pubs/structured-lwe.pdf)

**What recent lattice results use as input.** Straznickas and Weis reduce equivalent-key
recovery for HAWK to exact SVP in dimension at most $n/2+1$. The cyclotomic involution is
available on the public ring coordinates of a Gram matrix. A ring automorphism $\sigma$
normalizes the multiplication algebra through $\sigma M_a\sigma^{-1}=M_{\sigma(a)}$.
SHP asks whether an observer can even recognize the transformed module map. HAWK illustrates
the value of an available symmetry and supplies no instance of either branch of our game.
[[14]](https://eprint.iacr.org/2026/1593)

A November 2026 research release reports quantum algorithms for search module-LWE in
known ring coordinates. Its formal statements include a rectangular problem with a short
coefficient sampler for secret and error, and a square-matrix specialization with a
quasipolynomial bound for specified parameters and almost all matrices. In SHP the
observer receives transformed coordinates and must decide the origin of the transcript.
A search guarantee in known coordinates does not provide that decision procedure. The
result is self-published. [[15]](https://github.com/anthropics/formal-math/blob/487d55985d80f85f6b749248c513ec43eae38336/lattices/PaperDefs/P01/Cases.lean#L422-L446)
· [[16]](https://cirg.org/statements/1/)

## 8. The open problem

SHP-A asks whether the owner can retain fast private arithmetic while a polynomial-time observer of one expanded noisy system cannot recognize its module origin. Theorem 1 bounds the time needed to distinguish the two branches for every admissible family, with overwhelming success in each branch. The polynomial-time results rule out integral isometries, hidden isometries followed by a correction from a polynomial-size enumerable list, small displacement from a public shift, and small two-sided inverse dictionaries. The two schedules selected in §6 remain concrete questions. Their ternary cosets are typically distinguishable by exhaustive search. Their masked image, its transmitted basis and any efficiently observable target statistic are the objects a polynomial-time argument must address.

For SHP-B, the choice of witness matters. A compatible family key implies recognition, and Theorem 2 characterizes the failure of universal key recovery in terms of one-way functions. In its separating example the fast arithmetic itself is public. Whether every admissible family permits recovery of a fast presentation without a generating key is still open. Neither branch of this research program assumes a cost separation between ring-LWE and ordinary LWE.

*Provenance.* The question originated in an AI-assisted research discussion. The literature survey, drafting, computations and mathematical review were AI-assisted. Appendix B contains the code for the exact examples and candidate measurements.

## References

1. A. Langlois and D. Stehlé. [Worst-case to average-case reductions for module lattices](https://doi.org/10.1007/s10623-014-9938-4). Designs, Codes and Cryptography, 2015.
2. J. Bos, C. Costello, L. Ducas, I. Mironov, M. Naehrig, V. Nikolaenko, A. Raghunathan and D. Stebila. [Frodo: Take off the ring! Practical, Quantum-Secure Key Exchange from LWE](https://eprint.iacr.org/2016/659). ACM CCS, 2016.
3. D. Harvey and J. van der Hoeven. [Integer multiplication in time O(n log n)](https://www.texmacs.org/joris/nlogn/nlogn.pdf). Annals of Mathematics, 2021.
4. National Institute of Standards and Technology. [Module-Lattice-Based Key-Encapsulation Mechanism Standard](https://nvlpubs.nist.gov/nistpubs/fips/NIST.FIPS.203.pdf#page=33). FIPS 203, 2024, §4.3.
5. M. Bardet, A. Otmani and M. Saeed-Taha. [Permutation Code Equivalence is not Harder than Graph Isomorphism when Hulls are Trivial](https://arxiv.org/abs/1905.00073). IEEE ISIT, 2019.
6. R. J. McEliece. [A Public-Key Cryptosystem Based on Algebraic Coding Theory](https://ntrs.nasa.gov/api/citations/19780016269/downloads/19780016269.pdf#page=123). JPL, DSN Progress Report 42-44, 1978, pp. 114–116.
7. J. Ding and R. Lindner. [Identifying Ideal Lattices](https://eprint.iacr.org/2007/322.pdf#page=8). Cryptology ePrint Archive 2007/322, §3.
8. Y. Cheng, Y. Feng and Y. Pan. [Embedding Integer Lattices as Ideals into Polynomial Rings](https://doi.org/10.1145/3666000.3669688). ACM ISSAC, 2024.
9. L. Ducas and W. van Woerden. [On the Lattice Isomorphism Problem, Quadratic Forms, Remarkable Lattices, and Cryptography](https://wesselvanwoerden.com/publication/ducas-2021-lattice/LIP.pdf). EUROCRYPT, 2022, §3.
10. Y. Doröz, J. Hoffstein, J. Pipher, J. H. Silverman, B. Sunar, W. Whyte and Z. Zhang. [Fully Homomorphic Encryption from the Finite Field Isomorphism Problem](https://eprint.iacr.org/2017/548). PKC, 2018.
11. D. Das and A. Joux. [On the Hardness of the Finite Field Isomorphism Problem](https://eprint.iacr.org/2022/998). EUROCRYPT, 2023.
12. M. Roşca, A. Sakzad, D. Stehlé and R. Steinfeld. [Middle-Product Learning With Errors](https://eprint.iacr.org/2017/628). CRYPTO, 2017.
13. C. Peikert and Z. Pepin. [Algebraically Structured LWE, Revisited](https://web.eecs.umich.edu/~cpeikert/pubs/structured-lwe.pdf). Journal of Cryptology, 2024, §§3 and 5.
14. Z. Straznickas and S. A. Weis. [HAWK-n Key Recovery Reduces to SVP in Dimension n/2 + 1](https://eprint.iacr.org/2026/1593). Cryptology ePrint Archive 2026/1593, Theorem 6.1.
15. Anthropic. [Galactic quasi-polynomial quantum algorithms for integral and module lattices](https://github.com/anthropics/formal-math/blob/487d55985d80f85f6b749248c513ec43eae38336/lattices/papers/01-quasi-polynomial-quantum-algorithms.pdf). Research release, November 2026, Paper 1. The accompanying [formal MLWE definition and statement](https://github.com/anthropics/formal-math/blob/487d55985d80f85f6b749248c513ec43eae38336/lattices/PaperDefs/P01/Cases.lean) specify the additional square-matrix result.
16. Cryptography Incident Review Group. [Initial Assessment of Anthropic’s Findings on Lattice Cryptography](https://cirg.org/statements/1/). 30 November 2026.
17. V. Vaikuntanathan and O. Zamir. [Improving Algorithmic Efficiency Using Cryptography: Trapdoored Matrices and Applications](https://doi.org/10.1137/1.9781611978971.92). ACM-SIAM SODA, 2026. See also §4 of the [authors' preprint](https://arxiv.org/html/2502.13065v2#S4).
18. F. Benhamouda, C. Chen, S. Halevi, Y. Ishai, H. Krawczyk, T. Mour, T. Rabin and A. Rosen. [Encrypted Matrix-Vector Products from Secret Dual Codes](https://doi.org/10.1145/3719027.3765194). ACM CCS, 2025, §5.1.
19. Y. Jia. [On quasi-twisted codes over finite fields](https://doi.org/10.1016/j.ffa.2011.08.001). Finite Fields and Their Applications, 2012.
20. D. Lu and M. Shi. [Quasi-twisted codes as invariant subspaces](https://doi.org/10.3934/amc.2024038). Advances in Mathematics of Communications, 2025.
21. M. Baldi, M. Bianchi and F. Chiaraluce. [Security and complexity of the McEliece cryptosystem based on quasi-cyclic low-density parity-check codes](https://doi.org/10.1049/iet-ifs.2012.0127). IET Information Security, 2013.
22. H. Bennett and C. Peikert. [Hardness of Bounded Distance Decoding on Lattices in ℓp Norms](https://doi.org/10.4230/LIPIcs.CCC.2020.36). Computational Complexity Conference, 2020.
23. H. Lin and P. N. Vasudevan. [Provably Subexponential Algorithms for Bounded-Error LWE with Few Samples](https://arxiv.org/abs/2610.13043v1). arXiv:2610.13043v1, 9 October 2026. Preprint, Theorem 1.1 and Propositions 2.7–2.9.
24. T. Morimae, Y. Shirakawa and T. Yamakawa. [From Worst-Case Hardness of NP to Quantum Cryptography via Quantum Indistinguishability Obfuscation](https://drops.dagstuhl.de/storage/00lipics/lipics-vol374-icalp2026/html/LIPIcs.ICALP.2026.143/LIPIcs.ICALP.2026.143.html). ICALP, 2026, Definition 1.
25. T. Kailath, S. Y. Kung and M. Morf. [Displacement ranks of matrices and linear equations](https://www.sciencedirect.com/science/article/pii/0022247X79901240). Journal of Mathematical Analysis and Applications, 1979.
26. R. Beals, H. Buhrman, R. Cleve, M. Mosca and R. de Wolf. [Quantum Lower Bounds by Polynomials](https://arxiv.org/abs/quant-ph/9802049). Journal of the ACM, 2001.
27. Y. Fan and L. Lin. [Thresholds of Random Quasi-Abelian Codes](https://doi.org/10.1109/TIT.2014.2368138). IEEE Transactions on Information Theory 61(1), 82–90, 2015.
28. M. Hhan and H. Lee. [Trapdoored Clifford Operators and Applications](https://arxiv.org/abs/2610.01848v1). October 2026 preprint, Theorem 2.17.

## Appendix A. A symmetry test including singular images

This appendix supplies the matrix subroutine of Theorem 1. Its guarantee must survive a union over $K_n$ corrections. Simply accepting every singular Gram matrix would lose too much on dense inputs. We exploit the action on the *hull*, the subspace $W\cap W^\perp$.

**Lemma 3.** Use $h$ and $K_n$ from Theorem 1. There is a deterministic $q^{h^2}\operatorname{poly}(L)$ test on a full-rank $M\times N$ matrix $J$ that accepts whenever $W=\operatorname{im}J$ is invariant under a signed-permutation conjugate of $D_m$. Its acceptance probability on a uniform full-rank matrix, multiplied by $K_n$, is negligible.

**Test and completeness.** Compute $t=\dim(W\cap W^\perp)$ as the nullity of $J^tJ$. There are three cases.

1. For $t=0$, accept if the diagonal of the projector has at most $m$ distinct values. Invariance forces that repetition along the signed coordinate cycles (§3.3).
2. For $t\ge h$, accept.
3. For $0<t<h$, let the columns of $Z$ be any basis of the hull and write $z_i$ for row $i$ of $Z$. Enumerate $t\times t$ field matrices $R$ with $R^n=-I_t$. Accept if for some $R$ and some nonzero $z_i$ every $z_i R^j$, $0\le j<n$, occurs up to a sign among the rows of $Z$.

Indeed, if $Q=P D_m P^{-1}$ preserves $W$, its orthogonality also preserves the hull. Thus $QZ=ZR$ for an invertible $R$ and $R^n=-I_t$ because $Q^n=-I_M$. Each row in an entire signed coordinate cycle supplies its successors up to sign. Some row is nonzero when $t>0$. Changing the hull basis conjugates $R$ and preserves the test. The loop bound follows from enumerating at most $q^{t^2}$ matrices. For any enumerated $R$, the $n$ sign classes of $z_iR^j$ with $z_i\ne0$ are all distinct. Indeed the eigenvalues of $R$ are roots of $x^n+1$, hence have order $2n$ as $n$ is dyadic and $q$ is odd. For $0<j<n$, both $R^j-I$ and $R^j+I$ are invertible.

**Dense probability.** It suffices to treat large $n$, for which $h^2=o(n)$. When $t=0$ the frame argument of §3.4 applies with this growing $h$. Its absolute Gram point-probability error is bounded by $q^{-D/2}$ with constant one, and $a=h(h+1)/2=o(\min(N,M-N))$. Therefore the unconditional probability of $t=0$ and acceptance is at most $(1+o(1))q^m(m/q)^h$ under the dense full-rank law, uniformly over the nondegenerate image orbits. Multiplication by $K_n$ leaves this negligible.

For $t\ge h$, fix an $h$-space in the domain and change column basis so that its generators correspond to the first $h$ columns $Z_0$ of an unconditioned uniform $J$. If $J$ has full rank and this space is contained in the Gram kernel, $Z_0$ has rank $h$ and $Z_0^t Z_0=0$. The latter event has probability at most $2q^{-a}$ by the same Gram estimate in ambient dimension $M$. The remaining $N-h$ independent columns must each be orthogonal to all $h$ columns of $Z_0$, costing $q^{-h(N-h)}$ conditional on $Z_0$ having full rank. There are at most $2q^{h(N-h)}$ choices of the domain space by the Gaussian bound of §2.5. The dense full-rank probability for this case is at most $4q^{-a}/p_{M,N}$, again negligible after multiplication by $K_n$.

Finally fix $0<t<h$. Choose a $t$-space in the domain as the prospective Gram kernel and use the same column change. On the event in question the first $t$ columns $Z_0$ now give a basis of the hull. Before imposing this event their $M$ rows are independent uniform vectors in $\mathbb F_q^t$. For fixed $R,i$ condition on the value of their $i$-th row, assumed nonzero. Its other $n-1$ prescribed sign classes must occur in distinct further rows. A union bound over assignments of row positions gives probability at most $(2M/q^t)^{n-1}$. On $Z_0$ having full rank, the remaining columns of $J$ must lie in its orthogonal complement, at conditional cost $q^{-t(N-t)}$. The bound for the row event can discard the additional self-orthogonality requirement on $Z_0$. Multiplying by the number of choices of the domain space, at most $2q^{t(N-t)}$, cancels the last power of $q$. Sum over $i,R,t$, divide by $p_{M,N}$, and include all corrections. The resulting upper bound is

$$
\frac{2K_n h M q^{h^2}}{p_{M,N}}\left(\frac{2M}{q}\right)^{n-1}.
$$

Its logarithm tends to minus infinity at order $n\log n$, since $M=mn$, $q>n^2$, and the positive log factors are polylogarithmic. All three contributions after the union are negligible. ∎

## Appendix B. Reproducing the finite checks

The JavaScript below uses only Node.js built-ins. Save the contents of the code block as **shp-checks.cjs**. The first command enumerates the degree-two arrays, structured stacks and key witnesses, computes the two degree-four coset distances, and calculates the CRT table using exact integer comparisons. The other commands reproduce the candidate measurements in §6. The SHAKE256 streams make the runs repeatable. The proofs of admissibility and of Corollary 2 use the independent uniform key bits specified in §6.2.

~~~text
node shp-checks.cjs exact
node shp-checks.cjs pilot 64 4,8,16,32 grid
node shp-checks.cjs holdout 256 4,8,16,32 grid
node shp-checks.cjs targetcheck 64 8 target
node shp-checks.cjs basischeck 64 8,16,32 private
node shp-checks.cjs large64 128 64 finalists
node shp-checks.cjs large128 64 128 finalists
node shp-checks.cjs large256 16 256 finalists
~~~

For the **exact** output, the coset distance is the excess count divided by the total number of errors. For the other modes each output line is a JSON object for one degree. The four counts under **.i** denote shift rank, the Proposition 3 projector, first-entry repetition, and at most two diagonal values with invertible Gram. **dense.b** and the left/right pairs give the largest-bucket and equal-row counts. **.t** counts missing ternary representatives. **private** reports two-line hits and the upper medians of the two maximum-column-weight statistics in §6.4. The exhaustive tests cover the small examples. The candidate runs exercise the stated observers at the listed sizes.

<details>
<summary>JavaScript for exact enumeration and the candidate experiments</summary>

```javascript
"use strict";
const { createHash } = require("node:crypto");
const label = process.argv[2] || "pilot",
  trials = Number(process.argv[3] || 80);
const dims = (process.argv[4] || "8,16,32").split(",").map(Number);
const mode = process.argv[5] || "grid";
const leftMasks = ["P", "U1", "Ucap", "F1", "Fcap", "mix"];
const rightMasks = ["sign", "thin", "B1", "B2", "GL"];
function stream(key) {
  let buf = Buffer.alloc(0),
    off = 0,
    seq = 0;
  function bytes(c) {
    if (off + c > buf.length) {
      buf = createHash("shake256", { outputLength: 2048 })
        .update(key + "|" + seq++)
        .digest();
      off = 0;
    }
    const v = buf.subarray(off, off + c);
    off += c;
    return v;
  }
  function word() {
    return bytes(4).readUInt32LE();
  }
  return {
    bytes,
    bit: () => word() % 2,
    uniform(q) {
      const cap = 2 ** 32 - (2 ** 32 % q);
      let x;
      do {
        x = word();
      } while (x >= cap);
      return x % q;
    },
  };
}
function mod(x, q) {
  x %= q;
  return x < 0 ? x + q : x;
}
function priorityBytes(n) {
  return Math.ceil(Math.log2(2 * n) ** 2 / 8);
}
function permutation(N, r, n) {
  const x = Array.from({ length: N }, (_, i) => [Buffer.from(r.bytes(priorityBytes(n))), i]);
  x.sort((a, b) => a[0].compare(b[0]) || a[1] - b[1]);
  return x.map((t) => t[1]);
}
function fieldWord(q, r, n) {
  let x = 0;
  for (const b of r.bytes(priorityBytes(n))) x = (256 * x + b) % q;
  return x;
}
function prime(n) {
  let q = n * n + 1;
  for (; ; q++) {
    let ok = true;
    for (let i = 2; i * i <= q; i++)
      if (!(q % i)) {
        ok = false;
        break;
      }
    if (ok) return q;
  }
}
const transpose = (A) => Array.from({ length: A[0].length }, (_, i) => A.map((row) => row[i]));
const eye = (N) =>
  Array.from({ length: N }, (_, i) => Array.from({ length: N }, (_, j) => +(i === j)));
function product(A, B, q) {
  const bt = transpose(B);
  return A.map((row) =>
    bt.map((col) => {
      let v = 0;
      for (let k = 0; k < row.length; k++) v += row[k] * col[k];
      return v % q;
    }),
  );
}
// Reduced echelon form in the first `columns` columns; useful for inversion and pivot selection.
function rowReduce(a, q, inv, columns) {
  a = a.map((row) => row.slice());
  let r = 0,
    piv = [];
  for (let j = 0; j < columns && r < a.length; j++) {
    let i = r;
    while (i < a.length && !a[i][j]) i++;
    if (i === a.length) continue;
    if (i !== r) {
      [a[i], a[r]] = [a[r], a[i]];
    }
    const iz = inv[a[r][j]];
    for (let c = j; c < a[r].length; c++) a[r][c] = (a[r][c] * iz) % q;
    for (let b = 0; b < a.length; b++)
      if (b !== r && a[b][j]) {
        const v = a[b][j];
        for (let c = j; c < a[b].length; c++) a[b][c] = mod(a[b][c] - v * a[r][c], q);
      }
    piv.push(j);
    r++;
  }
  return { a, r, piv };
}
function rank(A, q, fieldInverses) {
  return rowReduce(A, q, fieldInverses, A[0].length).r;
}
function inverse(A, q, fieldInverses) {
  const I = eye(A.length),
    z = rowReduce(
      A.map((row, i) => row.concat(I[i])),
      q,
      fieldInverses,
      A.length,
    );
  return z.r < A.length ? null : z.a.map((row) => row.slice(A.length));
}
function randomMatrix(m, n, q, r) {
  return Array.from({ length: m }, () => Array.from({ length: n }, () => r.uniform(q)));
}
function ring(n, q, r) {
  return Array.from({ length: 2 }, () => {
    const v = Array.from({ length: n }, () => r.uniform(q));
    return Array.from({ length: n }, (_, i) =>
      Array.from({ length: n }, (_, j) => (i >= j ? v[i - j] : mod(-v[n + i - j], q))),
    );
  }).flat();
}
function full(make, n, q, fieldInverses) {
  for (;;) {
    const A = make();
    if (rank(A, q, fieldInverses) === n) return A;
  }
}
function rowSign(A, q, r, n) {
  return permutation(A.length, r, n).map((i) => {
    const s = r.bit() ? 1 : -1;
    return A[i].map((v) => mod(s * v, q));
  });
}
// Cap the product of the per-layer upper bounds (2 for U and 3 for F).
function leftSchedule(name, n) {
  let B = Math.log2(2 * n) ** 2,
    c = 1,
    F = [];
  for (let i = 0; ; i++) {
    let t = name === "mix" ? (i % 2 ? "F" : "U") : name[0];
    if (
      name === "P" ||
      ((name === "F1" || name === "U1") && i > 0) ||
      c * (t === "U" ? 2 : 3) > B
    )
      break;
    c *= t === "U" ? 2 : 3;
    F.push(t);
  }
  return F;
}
function left(A, name, n, q, r) {
  A = A.map((x) => x.slice());
  for (const t of leftSchedule(name, n)) {
    const p = permutation(A.length, r, n);
    for (let z = 0; z < p.length; z += 2) {
      const [i, j] = [p[z], p[z + 1]],
        s = r.bit() ? 1 : -1,
        x = A[i],
        y = A[j];
      A[i] = x.map((v, c) => mod(v + s * y[c], q));
      if (t === "F") A[j] = y.map((v, c) => mod(s * x[c] + 2 * v, q));
    }
  }
  return rowSign(A, q, r, n);
}
function right(A, name, n, q, fieldInverses, r) {
  if (name === "GL") {
    const G = full(() => randomMatrix(n, n, q, r), n, q, fieldInverses);
    return product(A, G, q);
  }
  let Z = transpose(A);
  if (name === "sign") return transpose(rowSign(Z, q, r, n));
  for (let pass = 0; pass < (name === "B2" ? 2 : 1); pass++) {
    const p = permutation(n, r, n);
    Z = p.map((i) => Z[i]);
    for (let step = 1; step < (name === "thin" ? 2 : n); step *= 2) {
      for (let i = 0; i < n; i++)
        if ((i & step) === 0) {
          const j = i + step,
            x = Z[i],
            y = Z[j],
            a = fieldWord(q, r, n),
            b = fieldWord(q, r, n);
          Z[i] = x.map((v, c) => (v + a * y[c]) % q);
          Z[j] = y.map((v, c) => (v + b * Z[i][c]) % q);
        }
    }
  }
  Z = permutation(n, r, n).map((i) => {
    const d = 1 + fieldWord(q - 1, r, n);
    return Z[i].map((v) => (v * d) % q);
  });
  return transpose(Z);
}
function shiftRows(A, n, q) {
  return A.map((row, i) => (i % n ? A[i - 1] : A[i + n - 1].map((x) => mod(-x, q))));
}
function imageTests(A, n, q, fieldInverses) {
  const shift = shiftRows(A, n, q);
  const at = transpose(A),
    G = inverse(product(at, A, q), q, fieldInverses);
  let projector = 1,
    pairing = 1,
    fewValues = 0;
  if (G) {
    const b = product(A, G, q),
      diag = b.map((row, i) => row.reduce((t, v, j) => t + v * A[i][j], 0) % q);
    const matches = diag.filter((x) => x === diag[0]).length;
    projector = +(matches >= n);
    pairing = +(matches >= 2);
    fewValues = +(new Set(diag).size <= 2);
  }
  return [
    +(
      rank(
        A.map((row, i) => row.concat(shift[i])),
        q,
        fieldInverses,
      ) <
      2 * n
    ),
    projector,
    pairing,
    fewValues,
  ];
}
function basisTests(A, q, h) {
  const hist = Array((q + 1) / 2).fill(0),
    fingerprints = new Set();
  let dup = 0;
  for (const row of A) {
    const w = row.map((x) => Math.min(x, mod(-x, q)));
    for (const v of w) hist[v]++;
    const key = w.sort((a, b) => a - b).join(",");
    if (fingerprints.has(key)) dup = 1;
    fingerprints.add(key);
  }
  return [+(Math.max(...hist) >= h), dup];
}
// Family-wise bound over all sign buckets for one dense matrix.
function threshold(n, q) {
  const K = 2 * n * n,
    p = 2 / q,
    fullRankProbability = Array.from({ length: n }, (_, j) => 1 - q ** (j - 2 * n)).reduce(
      (a, b) => a * b,
    );
  for (let h = 1; h <= K; h++) {
    let tail = 0,
      term = (1 - p) ** K;
    for (let i = 0; i <= K; i++) {
      if (i >= h) tail += term;
      term *= (((K - i) / (i + 1)) * p) / (1 - p);
    }
    if ((((q + 1) / 2) * tail) / fullRankProbability <= 0.01) return h;
  }
}
function hasTernaryRepresentative(A, z, n, q, fieldInverses) {
  const pivotRows = rowReduce(transpose(A), q, fieldInverses, A.length).piv;
  const inv = inverse(
      pivotRows.map((i) => A[i]),
      q,
      fieldInverses,
    ),
    L = product(A, inv, q);
  for (let c = 0; c < 3 ** n; c++) {
    let t = c;
    const w = pivotRows.map((i) => {
      const e = (t % 3) - 1;
      t = Math.floor(t / 3);
      return z[i] - e;
    });
    if (
      A.every((_, j) => {
        const u = mod(z[j] - L[j].reduce((v, x, i) => v + x * w[i], 0), q);
        return u === 0 || u === 1 || u === q - 1;
      })
    )
      return true;
  }
  return false;
}
function pairLine(A, q, fieldInverses) {
  for (let i = 0; i < A.length; i++)
    for (let j = 0; j < i; j++) {
      const slopes = new Set();
      for (let k = 0; k < A.length; k++) {
        const x = A[i][k],
          y = A[j][k];
        if (x || y) slopes.add(x ? (y * fieldInverses[x]) % q : q);
        if (slopes.size > 2) break;
      }
      if (slopes.size <= 2) return 1;
    }
  return 0;
}
// The matrices in this routine are available to the experimenter only.
function privateAudit(n, q, fieldInverses) {
  const auditResults = {};
  for (const name of rightMasks) {
    let positive = 0,
      inverseWidths = [],
      actionWidths = [];
    for (let i = 0; i < trials; i++) {
      const r = stream(["shpa-v1", label, n, i, "private." + name].join(":"));
      const S = right(eye(n), name, n, q, fieldInverses, r),
        si = inverse(S, q, fieldInverses);
      if (!si) throw Error("singular");
      positive += pairLine(S, q, fieldInverses);
      inverseWidths.push(Math.max(...transpose(si).map((row) => row.filter(Boolean).length)));
      let base = S,
        best = n;
      for (let j = 1; j < n; j++) {
        base = shiftRows(base, n, q);
        const X = product(si, base, q);
        best = Math.min(
          best,
          Math.max(...transpose(X).map((row) => row.filter(Boolean).length)),
        );
      }
      actionWidths.push(best);
    }
    const med = (x) => x.sort((a, b) => a - b)[Math.floor(x.length / 2)];
    auditResults[name] = [positive, med(inverseWidths), med(actionWidths)];
  }
  return auditResults;
}
// Exhaustive checks. All arrays below are over the stated prime field.
function* digitVectors(length, radix) {
  for (let code = 0; code < radix ** length; code++) {
    let v = code;
    const digits = [];
    for (let j = 0; j < length; j++) {
      digits.push(v % radix);
      v = Math.floor(v / radix);
    }
    yield digits;
  }
}
function multiplicationBlock(coeff, q) {
  const n = coeff.length;
  return Array.from({ length: n }, (_, i) =>
    Array.from({ length: n }, (_, j) =>
      i >= j ? coeff[i - j] : mod(-coeff[n + i - j], q)));
}
function isRingBlock2(rows) {
  return rows[0][0] === rows[1][1] && mod(rows[0][1] + rows[1][0], 5) === 0;
}
function exactPlanes() {
  const q = 5, inv = [0, 1, 3, 2, 4], planes = new Map();
  const shiftRanks = [0, 0, 0], hullDimensions = [0, 0, 0];
  let fullRank = 0, systematicRejected = 0, projectorRejected = 0;

  // Both decisions depend only on the plane. Cache them for its ordered bases.
  for (const entries of digitVectors(8, q)) {
    const Y = Array.from({ length: 4 }, (_, i) => entries.slice(2*i, 2*i+2));
    const basis = rowReduce(transpose(Y), q, inv, 4);
    if (basis.r !== 2) continue;
    fullRank++;
    const key = basis.a.flat().join(",");
    if (!planes.has(key)) {
      const W = transpose(basis.a), shifted = shiftRows(W, 2, q);
      const shiftRank = rank(W.map((row, i) => row.concat(shifted[i])), q, inv);
      shiftRanks[shiftRank - 2]++;
      hullDimensions[2 - rank(product(basis.a, W, q), q, inv)]++;
      const headInverse = inverse(W.slice(0, 2), q, inv);
      const systematic = !headInverse || isRingBlock2(product(W.slice(2), headInverse, q));
      planes.set(key, [systematic, imageTests(W, 2, q, inv)[1]]);
    }
    const [systematic, projector] = planes.get(key);
    if (!systematic) systematicRejected++;
    if (!projector) projectorRejected++;
  }

  const permutations = [...digitVectors(4, 4)].filter(p => new Set(p).size === 4);
  let structured = 0, structuredBoth = 0, permutedPass = 0;
  let keyTrials = 0, verifying = 0, alternate = 0;
  const paritySigns = [1, -1, -1, 1];
  for (const coeff of digitVectors(4, q)) {
    const Y = multiplicationBlock(coeff.slice(0, 2), q).concat(
      multiplicationBlock(coeff.slice(2), q));
    const basis = rowReduce(transpose(Y), q, inv, 4);
    if (basis.r !== 2) continue;
    structured++;
    if (planes.get(basis.a.flat().join(",")).every(Boolean)) structuredBoth++;
    for (const p of permutations) {
      permutedPass += imageTests(p.map(i => Y[i]), 2, q, inv)[1];
    }
    for (let planted = 0; planted < 4; planted++) {
      for (let candidate = 0; candidate < 4; candidate++) {
        keyTrials++;
        const sign = paritySigns[planted] * paritySigns[candidate];
        const unmasked = Y.map(([x, y]) => [x, mod(sign * y, q)]);
        if (isRingBlock2(unmasked.slice(0, 2)) && isRingBlock2(unmasked.slice(2))) {
          verifying++;
          if (candidate !== planted) alternate++;
        }
      }
    }
  }
  return { arrays: q**8, fullRank, planes: planes.size, shiftRanks, hullDimensions,
    systematicRejected, projectorRejected, structured, structuredBoth, permutedPass,
    keyTrials, verifying, alternate };
}
function exactShearCosets(coeff) {
  const n = 4, q = 17, inv = [0, 1];
  for (let a = 2; a < q; a++) inv[a] = q - ((Math.floor(q/a) * inv[q%a]) % q);
  const Y = eye(n).concat(multiplicationBlock(coeff, q));
  Y[0] = Y[0].map((x, j) => mod(x + Y[n][j], q));
  // Subtract the unique image vector matching the four pivot coordinates.
  const piv = rowReduce(transpose(Y), q, inv, 2*n).piv;
  const lift = product(Y, inverse(piv.map(i => Y[i]), q, inv), q);
  function syndrome(v) {
    return lift.map((row,i) => mod(
      v[i] - row.reduce((sum,c,j) => sum + c*v[piv[j]], 0), q)).join(",");
  }
  const diff = new Map();
  for (const digits of digitVectors(2*n, 3)) {
    const e = digits.map(v => v - 1), transformed = e.slice();
    transformed[0] += e[n];
    const a = syndrome(e), b = syndrome(transformed);
    diff.set(a, (diff.get(a) || 0) + 1);
    diff.set(b, (diff.get(b) || 0) - 1);
  }
  const total = 3**(2*n);
  const excess = [...diff.values()].reduce((s,c) => s + Math.abs(c), 0) / 2;
  return { excess, total };
}
function exactCrtBounds() {
  const rows = [];
  for (let n = 2; n <= 512; n *= 2) {
    const q = prime(n), B = Math.log2(2*n)**2;
    let d = 1, power = q % (2*n);
    while (power !== 1) { power = (power*(q % (2*n))) % (2*n); d++; }
    const cap = BigInt((1+B)**2 * 2*n)**BigInt(n);
    let j = 0;
    while (j+d <= n && BigInt(q)**BigInt(2*(j+d)) <= cap) j += d;
    const active = n-j, denominator = BigInt(q)**BigInt(active);
    rows.push({ n, q, d, active, drawnBelowOne: 3n**BigInt(2*n) < denominator,
      allBelowOne: 9n**BigInt(2*n) < denominator });
  }
  return rows;
}
if (label === "exact") {
  console.log(JSON.stringify({ planes: exactPlanes(),
    shearCosets: exactShearCosets([3,1,7,2]), zeroBlockCosets: exactShearCosets([0,0,0,0]),
    crt: exactCrtBounds() }, null, 2));
  process.exit(0);
}
if (
  !["grid", "target", "private", "finalists"].includes(mode) ||
  !Number.isInteger(trials) ||
  trials < 1 ||
  !dims.length ||
  dims.some((n) => !Number.isInteger(n) || n < 2 || n > 256 || (n & (n - 1)) !== 0)
)
  throw new Error("Use dyadic n between 2 and 256 and a positive integer number of trials.");
if (mode === "target" && dims.some((n) => n > 8))
  throw new Error("Exact target enumeration in this script is provided through n=8.");
for (const n of dims) {
  const q = prime(n),
    fieldInverses = [0, 1];
  for (let i = 2; i < q; i++)
    fieldInverses[i] = q - ((Math.floor(q / i) * fieldInverses[q % i]) % q);
  if (mode === "private") {
    console.log(
      JSON.stringify({
        n,
        q,
        reps: trials,
        label,
        private: privateAudit(n, q, fieldInverses),
      }),
    );
    continue;
  }
  const h = threshold(n, q),
    total = {};
  function count(key, v) {
    const b = (total[key] ??= Array(v.length).fill(0));
    v.forEach((x, i) => (b[i] += Number(x)));
  }
  for (let i = 0; i < trials; i++) {
    const rng = (id) => stream(["shpa-v1", label, n, i, id].join(":"));
    const ringStream = rng("ring"),
      denseStream = rng("dense"),
      A = full(() => ring(n, q, ringStream), n, q, fieldInverses),
      D = full(() => randomMatrix(2 * n, n, q, denseStream), n, q, fieldInverses);
    count("dense.i", imageTests(D, n, q, fieldInverses));
    count("dense.b", basisTests(D, q, h));
    // A coset is unchanged by adding Yv. Its test may use Te directly.
    const target = n <= 4 || mode === "target";
    let e;
    if (target) {
      const errorStream = rng("e");
      e = Array.from({ length: 2 * n }, () => mod(errorStream.uniform(3) - 1, q));
      count("dense.t", [!hasTernaryRepresentative(D, e, n, q, fieldInverses)]);
    }
    for (const l of mode === "finalists" ? ["Fcap", "mix"] : leftMasks) {
      const transformed = left(
        target ? A.map((v, j) => v.concat(e[j])) : A,
        l,
        n,
        q,
        rng("left." + l),
      );
      const Y = target ? transformed.map((v) => v.slice(0, n)) : transformed;
      count(l + ".i", imageTests(Y, n, q, fieldInverses));
      if (target)
        count(l + ".t", [
          !hasTernaryRepresentative(
            Y,
            transformed.map((v) => v[n]),
            n,
            q,
            fieldInverses,
          ),
        ]);
      for (const r of mode === "target"
        ? []
        : mode === "finalists"
          ? ["B2", "GL"]
          : rightMasks) {
        const Z = right(Y, r, n, q, fieldInverses, rng("right." + r));
        count(l + "." + r, basisTests(Z, q, h));
      }
    }
  }
  console.log(JSON.stringify({ n, q, h, reps: trials, label, total }));
}
```

</details>
