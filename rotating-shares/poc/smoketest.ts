// Smoke test: run with `npx tsx smoketest.ts` (after `npm i -D tsx`)
// Or: copy into a vitest spec. We just want quick confidence the invariants hold.

import {
  generateWallet,
  refreshShares,
  reconstructPrivate,
  signWithShares,
  verifySignature,
  attackerReconstruction,
  scalarToHex,
} from './src/lib/crypto.js';

console.log('1. generate wallet (4 parties)');
const w = generateWallet(4);
console.log('   address:', w.address);
console.log('   d (reconstructed):', '0x' + scalarToHex(reconstructPrivate(w.shares)).slice(0, 16) + '…');

console.log('\n2. capture a share at epoch 0');
const stolen = w.shares[1];
console.log('   stolen share[1] =', '0x' + scalarToHex(stolen).slice(0, 16) + '…');

console.log('\n3. rotate shares 3 times');
let shares = w.shares;
for (let i = 0; i < 3; i++) {
  const r = refreshShares(shares);
  shares = r.shares;
  console.log(`   epoch ${i + 1}: share[1] =`, '0x' + scalarToHex(shares[1]).slice(0, 16) + '…');
}

console.log('\n4. invariant check: reconstructed secret unchanged');
const dAfter = reconstructPrivate(shares);
const dBefore = reconstructPrivate(w.shares);
console.log('   d before:', '0x' + scalarToHex(dBefore).slice(0, 16) + '…');
console.log('   d after :', '0x' + scalarToHex(dAfter).slice(0, 16) + '…');
console.log('   match:', dBefore === dAfter ? '✓' : '✗');

console.log('\n5. sign + verify with rotated shares');
const msg = new TextEncoder().encode('transfer 1 BTC to alice');
const { signature } = signWithShares(shares, msg);
const valid = verifySignature(w.publicKey, msg, signature);
console.log('   signature valid against stable pub key:', valid ? '✓' : '✗');

console.log('\n6. attacker uses stolen (epoch 0) share with current shares');
const fake = attackerReconstruction(stolen, 1, shares);
console.log('   attacker d\' :', '0x' + scalarToHex(fake).slice(0, 16) + '…');
console.log('   matches real d:', fake === dAfter ? '✗ ATTACK SUCCEEDED' : '✓ attack failed');
