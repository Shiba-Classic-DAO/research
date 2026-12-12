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
