# A DAO Treasury No Single Member Can Empty: M-of-N Approval on Squads v4

**Label: Concept, not an audit.** As of 6 December 2026. Idea no. 9 from the Shiba Classic idea
collection "Quantum, AI and crypto". The worked example is unaudited proof-of-concept code. It has
never held funds. It completed one run on Solana devnet, a test network (section 4.4), and
none on mainnet. This is not investment advice.

## In short

A community treasury should not depend on one person. No single member, stolen device, insider or
service operator should be able to move the funds. The rule is simple: M of N members must agree.

The first design for this used Lit Protocol, where a network of nodes signed with a shared key.
Lit has since retired that network. Its successor signs each request on a single machine. That
breaks the rule above. So the design was rebuilt on [Squads v4](https://github.com/Squads-Protocol/v4),
an on-chain [multisig](https://shibaclassic.io/en/glossary/#multisig) program on Solana.

Each approval in the new design carries two signatures. The member's
[Ed25519](https://shibaclassic.io/en/glossary/#ed25519) signature goes on chain and is what Squads
counts. An [ML-DSA](https://shibaclassic.io/en/glossary/#ml-dsa) signature over the same proposal is
kept off chain as evidence. It does not control the funds. The result is
[PQ-hardened, not PQ-safe](https://shibaclassic.io/en/glossary/#pq-hardened-pq-safe).

## 1. Goal and threat model

These parties must not be able to move funds on their own:

| actor | what they have | what must stop them |
| --- | --- | --- |
| one member | one valid key | M ≥ 2 approvals are needed |
| one stolen device | that member's key and local data | same as above; local data is encrypted |
| one insider | knowledge of the setup, maybe one key | no admin key that bypasses the vote |
| one operator | the service that signs or relays | the operator must not be able to sign alone |

Two more goals:

- **A stable address** while members come and go.
- **Evidence that lasts:** who approved what stays provable, even if Ed25519 falls one day.

Out of scope: M members acting together, and an attacker who breaks Ed25519 (section 6).

## 2. Three ways to get M-of-N

### 2.1 An on-chain multisig program

Each member keeps a normal key. A program holds the funds, counts approvals and pays only at the
threshold. There is no shared key.

The cost: each approval is an on-chain transaction, and the program must be trusted (section 6).

### 2.2 Threshold signatures and MPC

One key exists, but nobody holds it. M share holders run a protocol that yields one ordinary
signature. [Rotating Shares, Stable Address](../rotating-shares/) explains this.

The cost: complex protocols, parties online together, and an address that *is* the public key on
Solana, so the key cannot change later ([PQ-Hardened, Not PQ-Safe](../pq-hardened-wallets/)).

### 2.3 Signing inside trusted hardware (TEE)

A service signs inside a trusted execution environment, and only when its rules, such as "M of N
members agreed", are met. Trust sits in the hardware vendor and the operator. Whether one machine or
several sign makes the difference.

### 2.4 Why the project moved from 2.3 to 2.1

The first version of the reference implementation, built in May 2026, used Lit Protocol's Datil
network [1]. Datil combined 2.2 and 2.3. Lit's launch posts describe Datil nodes run by node
operators inside AMD SEV-SNP virtual machines [2][3]. Lit's own description of its pre-v3 network:
key shares are spread "across multiple nodes that must coordinate to sign or decrypt" [4].

Then three things changed:

- On 26 February 2026 Lit announced its v3, Chipotle [4]. Datil was to sunset 30 days after
  Chipotle reached production. Lit's posts give conflicting target dates, so we give none.
- Chipotle drops the threshold model. The post lists "Single-machine execution" and says each
  request "runs inside one TEE enclave rather than coordinating across multiple nodes" [4].
- The npm registry marks the v7 SDK as deprecated. On 6 December 2026, `npm view` returned this
  message for `@lit-protocol/lit-node-client` 7.3.0, 7.3.1 and 7.4.0 [5]: "This package targets a
  retired Lit Protocol network and is no longer maintained." The same message is set on
  `@lit-protocol/lit-client` 8.3.1, the v8 SDK.

One enclave per request may be fast and attested. But it is one machine, and so one operator who
could sign: the party the threat model excludes. So the signing layer moved to an on-chain multisig
[1].

The original promise "no device ever holds the whole key" changes with it. On Squads there is no
shared key; each member holds a complete key of their own. What remains is the property that
matters: **no single key can move the funds.**

## 3. How Squads v4 does it

Squads v4 is an open-source Solana program (AGPL-3.0) at
`SQDS4ep65T869zMMBKyuUq6aD6EgTu8psMjkvj52pCf` on mainnet-beta and devnet, per its README [6] and the
`PROGRAM_ADDRESS` export of the SDK `@sqds/multisig` 2.1.4. Source lines below are
from commit `3a39735` of `main` (9 November 2026) [7].

**The multisig account.** It stores the members, each with permission bits Initiate, Vote and
Execute, the threshold, a time lock and a transaction counter
([`multisig.rs` L11-41, L258-263](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/multisig.rs#L11-L41)).
An invariant runs after every change. Among other things, the threshold must be at least 1 and at
most the number of voters
([L174-181](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/multisig.rs#L174-L181)).

**The vault is the treasury address.** Funds do not sit in the multisig account. They sit in a
vault, a program-derived address with seeds `"multisig"`, the multisig address, `"vault"` and an
index
([`vault_transaction_execute.rs` L101-107](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/vault_transaction_execute.rs#L101-L107)).
It has no private key; the program signs for it. No seed is a member key, so the address survives
member changes. The README warns that funds sent to the
multisig account instead of the vault "may not be recoverable" [6].

**Proposals and approvals.** A payment is a vault transaction plus a proposal. Members with the
Vote permission approve. When the number of approvals reaches the threshold, the proposal turns
`Approved` with a timestamp
([`proposal.rs` L43-64](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/proposal.rs#L43-L64)).
Rejections work the same way, with a cutoff at which the threshold can no longer be reached
([`multisig.rs` L219-228](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/multisig.rs#L219-L228)).

**Execution.** A member with Execute permission runs the approved transaction. The program checks
that the proposal is `Approved` and that the time lock has passed, then signs for the vault
([`vault_transaction_execute.rs` L57-83](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/vault_transaction_execute.rs#L57-L83)).

**Time lock.** `time_lock` is the number of seconds between approval and execution. It is capped
at three months (`MAX_TIME_LOCK`,
[`multisig.rs` L9](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/multisig.rs#L9)).
During that window, threshold-many members can cancel an approved proposal
([`proposal_vote.rs` L76-82, L116-131](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/proposal_vote.rs#L76-L131)).

**Member changes.** A config transaction carries actions such as `AddMember`, `RemoveMember`,
`ChangeThreshold` and `SetTimeLock`
([`config_transaction.rs` L51-93](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/config_transaction.rs#L51-L93)).
It is voted like a payment and edits the multisig account in place
([`config_transaction_execute.rs` L111-135](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/config_transaction_execute.rs#L111-L135)).
Each such change marks all earlier transactions as stale. A stale proposal can no longer be voted
on ([`proposal_vote.rs` L70-74](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/proposal_vote.rs#L70-L74)).

**The config authority.** A multisig can name a `config_authority`, one key that may change members
and threshold alone. The code comment calls such a multisig "controlled". The convention is the
default key, which makes the multisig "autonomous": every change goes through a vote
([`multisig.rs` L15-24](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/multisig.rs#L15-L24)).
Config transactions are only allowed when no authority is set
([`config_transaction_create.rs` L47-53](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/config_transaction_create.rs#L47-L53)).
For our threat model, the authority must be empty. Otherwise it is the single insider key.

**Audits.** The README lists reports by OtterSec, Neodyme, Certora (with formal verification) and
Trail of Bits in the
[`audits/` folder](https://github.com/Squads-Protocol/v4/tree/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/audits)
[6]. It names `64af733` (19 November 2024) as the "final and fully audited commit". We did not read
the reports. One README link, to the final 2024 OtterSec report, gave HTTP 404 on 6 December 2026.
The folder holds that report as `ottersec_squads_v4_report_2024_final.pdf`.

`main` is 108 commits past the audited commit. Of the program files cited here, only
`config_transaction.rs` changed: an import, and the spending-limit comment used in section 6 [8].

## 4. The reference implementation

[keymesh-treasury](https://github.com/Shiba-Classic-DAO/keymesh-treasury) is an Apache-2.0 proof
of concept. Its README states that the Lit layer was removed and the signing layer rebuilt on Squads
v4 [1]. We read `main` at commit `43bc6c4`.

### 4.1 The adapter

[`squads-adapter.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/squads-adapter.ts)
implements a `MultisigProvider` interface from
[`abstractions.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/abstractions.ts).
Transactions are built with the official SDK and signed by the member's wallet.

Creation sets no config authority and no time lock, and gives every member all three permissions:

```ts
const tx = multisig.transactions.multisigCreateV2({
  // ...
  // No config authority: member or threshold changes need an M-of-N
  // config transaction, so no single key can rewrite the multisig.
  configAuthority: null,
  threshold: config.threshold,
  members,
  timeLock: 0,
  // ...
});
```

The program stores a missing authority as the default key
([`multisig_create.rs` L88](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/multisig_create.rs#L88)),
which makes the multisig autonomous.

A proposal is a System Program transfer out of the vault, wrapped in `vault_transaction_create`
and `proposal_create` in one transaction. The adapter also computes an **instruction hash**: SHA-256
over a domain-tagged, length-prefixed encoding of the wrapped message. It can compute this hash
from the bytes it sends and later from the account the program stored. Members compare the two.

`execute()` also checks the on-chain status and approvals, as "defence in depth".

### 4.2 The ML-DSA approval attestation

[`approval-attestation.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/approval-attestation.ts)
adds the second signature. Each member signs, with ML-DSA-65:

```
"keymesh/squads-v4/approval" ‖ version (1 byte) ‖ multisig address (32) ‖ tx index (u64 LE) ‖ instruction hash (32)
```

`approveWithAttestation()` reads the instruction hash from the chain, sends the on-chain approval,
then signs the attestation:

```ts
const instructionHash = await provider.instructionHash(transactionIndex);
if (expectedInstructionHash !== undefined &&
    toHex(instructionHash) !== expectedInstructionHash.toLowerCase()) {
  throw new Error('on-chain transaction does not match the proposal shown; not approving');
}
const signature = await provider.approve(transactionIndex);
```

`verifyOnChainApprovalQuorum()` counts a record only if the member is an on-chain voter and the
signature verifies with that member's key from the local registry. The key a record carries is
ignored.

**What it proves.** A holder of a given ML-DSA key signed a statement about one exact proposal: this
multisig, this index, this transaction content. ML-DSA is the NIST standard FIPS 204 [9] and is
believed to resist quantum attacks. So the statement stays checkable even if Ed25519 is broken
later.

**What it does not prove or do:**

- It does not move or protect funds. On chain, approval is still Ed25519. An attacker who breaks a
  member's Ed25519 key can approve on chain without any ML-DSA signature.
- It does not bind the ML-DSA key to the member on chain. That link lives in a local registry. A
  later proof needs the registry and the records to survive, and a reason to trust them.
- It is not a gate. The on-chain approval is sent first. The ML-DSA signature follows only if the
  member has an ML-DSA key in this app. An approval made with another Squads client has no
  attestation.
- The hash comparison runs only if the caller passes the expected hash. The subject does not name
  the network, so a devnet and a mainnet record cannot be told apart by the signed bytes alone.

### 4.3 Encrypted state sync

[`state-sync.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/state-sync.ts)
shares local state, such as member labels and attestations, as one AES-256-GCM blob, signed with
ML-DSA-65 and stored in an SPL Record account derived from the sync account. Until 6 December 2026 the
blob went into Memo transactions, which could never be sent: one blob is many times larger than a
whole Solana transaction (1232 bytes), and the ML-DSA signature alone is 3309 bytes. On devnet the
record transport carried a state with 3 members and 5 proposals: 270 534 bytes, 329 transactions,
0.697 SOL rent (refunded when the record is closed), read back and verified by a second instance.
That size is itself a finding; every approval carries its signature and key in hex. A blob is adopted only if its signer is a member this
device already trusts. A change of members, threshold or keys also needs ML-DSA config signatures
from at least `threshold` trusted members (`verifyRemoteState`). The chain stays the authority for
funds.

### 4.4 What is not done yet

From the README's own list [1], and what the code shows:

- **One devnet run, no more.** On 6 December 2026 the demo script completed the full flow on Solana
  devnet: a 2-of-3 multisig, a proposed 0.01 SOL transfer, two approvals with ML-DSA attestations,
  execution. Both approvals passed the check that the instruction hash on chain equals the one the
  member was shown. Proposal [4EA2uLCm…](https://explorer.solana.com/tx/4EA2uLCmphUEJz4dNhuydz42MG674LiDudyseevLnPoe4oaqsekXa5dQkVwAupxZa94eXS1uYRcm2dSkabfdSD7F?cluster=devnet), execution [4T5GVSft…](https://explorer.solana.com/tx/4T5GVSftZHYoBpnEaSQM82vRtj2YoBLcRyS94ph6PdEAoQgrDDwHU9pRbMLaC7gYaZqiS6rNwj1fQeSqSSSdDCv1?cluster=devnet), both finalized
  without error. That is one run on a test network, not a test of a real treasury. The README
  reports 85 SDK and 42 web tests passing.
- **Invitee keys exist in the SDK, not yet in the app.** Setup only collects Solana addresses. Since
  6 December 2026 the SDK has key cards: an invitee signs their ML-DSA and ML-KEM public keys with
  their Solana wallet and proves possession of the ML-DSA key. A card may fill an empty slot without a
  quorum; replacing a key needs M-of-N. The app does not create or import cards yet, so with M ≥ 2
  the ML-DSA approval quorum still cannot be met in practice.
- **No UI for member changes**, though Squads supports them.
- **The sync key is not rotated.** A removed member can still read later state, though not write it.
  The README names the missing piece: a per-member ML-KEM key to deliver a new sync key.
- **The sync account's secret key is part of the shared state**, acceptable "for a devnet proof of
  concept only".
- **Not audited.**

## 5. What the design achieves

Against section 1: one member or device gives one vote, and Squads demands M ≥ 2 on chain. No
insider key changes the rules alone. No operator can sign. The vault address outlives member
changes on the same multisig.

## 6. Honest limits

- **Ed25519 on chain.** Every approval and every Solana transaction is Ed25519. A quantum attacker
  who derives M members' private keys from their public keys controls the vault. On Solana an
  address is the public key, so these keys are exposed from the start. The ML-DSA layer does not
  stop this. The deployed program cannot change (see below). Post-quantum members at this program
  id would need the Solana runtime to verify a post-quantum signer that the program sees as an
  ordinary signer. Anything else means a new program, and so a new vault address. For the chain
  side, see [PQ-Hardened, Not PQ-Safe](../pq-hardened-wallets/).
- **Key loss.** The Squads README warns that lost keys can block execution, and that keyholders who
  become unavailable can lock funds "forever" without succession planning [6]. If more than N − M
  members lose their keys, nobody can reach the threshold, and no config change can fix it.
- **Collusion.** M members together can move everything; that is what M-of-N means. A time lock
  gives others a window to notice. keymesh sets it to zero.
- **Approved means approved.** A payment approved before a member was removed can still be
  executed. The program comment says stale vault transactions "CAN be executed if they were approved
  before becoming stale"
  ([`vault_transaction_execute.rs` L77-78](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/instructions/vault_transaction_execute.rs#L77-L78)).
  Removing a compromised member does not cancel what they already helped approve. Cancelling needs
  a threshold vote.
- **Blind signing.** The wallet signs `proposal_approve`, which names an index, not the payment. The
  wallet prompt cannot show recipient or amount. The instruction-hash check helps only if the app
  that shows the hash is honest, and the data it reads from an RPC node is correct.
- **Spending limits bypass the vote.** Squads can attach a spending limit that lets named keys spend
  up to an amount without a vote. Adding one needs a config transaction. The current comment in
  [`config_transaction.rs` L77-84](https://github.com/Squads-Protocol/v4/blob/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src/state/config_transaction.rs#L77-L84)
  says a removed member who is still listed can keep using it. At the audited commit the comment
  said the opposite. The only code change in `spending_limit_use.rs` removes an unused binding, so
  we read this as a corrected comment, not a changed rule. keymesh creates none. A treasury
  policy should forbid them or review them like payments.
- **The Squads program itself.** A program bug affects every vault. The audits cover the program,
  not this integration. The Squads README says nothing about the upgrade authority. We measured it. On 6 December 2026, `getAccountInfo` on mainnet-beta
  showed the program data account `Fy3YMJCvwbAXUgUM5b91ucUVA3jYzwWLHL3MwBqKsh8n` with authority
  `null`. Its last deployment was at slot 302582236 (20 November 2024, by block time). Solana's
  documentation states that setting the upgrade authority to `None` "makes the program immutable"
  [10]. On devnet the same program still has an upgrade authority. We did not compare the mainnet
  bytecode with the audited source; the README describes how to do so with `solana-verify` [6].
- **The client.** The app, its dependencies and the browser wallet are attack surface too.

## 7. Open questions

- Which time lock fits a community treasury: long enough for members to notice, short enough to pay
  bills?
- Key cards bind an ML-DSA key to a Solana key, but the first valid card for an empty slot wins.
  Is that acceptable, or should a slot fill also need the inviter's confirmation?
- Should the attestation subject include the network and the vote type, and how should records be
  archived so they outlive the app?
- Could a successor multisig program require an ML-DSA approval on chain, once Solana can verify one
  at acceptable cost? The evidence layer would become a control, at the price of a new vault
  address.
- Where should members' keys live? [Physics-Bound Keys](../physics-bound-keys/) suggests chip-bound
  ML-DSA keys with M-of-N as recovery.

In the series, this paper builds on idea no. 5 ([Rotating Shares, Stable Address](../rotating-shares/))
for threshold keys, and on ideas no. 7 and 8 ([PQ-Hardened, Not PQ-Safe](../pq-hardened-wallets/))
for the honest wording. Corrections and ideas are welcome as issues in this repository.

## Sources

All links checked on 6 December 2026.

1. Shiba Classic DAO, keymesh-treasury, README and ARCHITECTURE.md (`main`, commit `43bc6c4`).
   <https://github.com/Shiba-Classic-DAO/keymesh-treasury> ·
   <https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/ARCHITECTURE.md>
2. Lit Protocol, *Lit Network Launch Announcement: Introducing Datil*, 9 July 2024.
   <https://spark.litprotocol.com/introducing-the-datil-networks/>
3. Lit Protocol, *Lit v0.1: The Datil Mainnet Beta is Live*, 15 August 2024.
   <https://spark.litprotocol.com/datil-mainnet-is-live/>
4. Lit Protocol, *Introducing Lit Protocol v3 - Chipotle*, 26 February 2026.
   <https://spark.litprotocol.com/introducing-lit-protocol-v3-chipotle/>
5. npm registry, `@lit-protocol/lit-node-client`, deprecation field of versions 7.3.0, 7.3.1 and
   7.4.0 (`npm view @lit-protocol/lit-node-client@7 deprecated`).
   <https://www.npmjs.com/package/@lit-protocol/lit-node-client>
6. Squads Protocol v4, README (sections "Program (Smart contract) Addresses", "Responsibility",
   "Verifying the code", "Security"). <https://github.com/Squads-Protocol/v4>
7. Squads Protocol v4, program source at commit `3a39735`.
   <https://github.com/Squads-Protocol/v4/tree/3a39735d0c56249bf2ce4b16b3229d7be87ad55f/programs/squads_multisig_program/src>
8. Squads Protocol v4, comparison of the audited commit `64af733` with `3a39735`.
   <https://github.com/Squads-Protocol/v4/compare/64af7330413d5c85cbbccfd8c27a05d45b6e666f...3a39735d0c56249bf2ce4b16b3229d7be87ad55f>
9. NIST, FIPS 204, *Module-Lattice-Based Digital Signature Standard*, 13 August 2024.
   <https://csrc.nist.gov/pubs/fips/204/final>
10. Solana documentation, *Program Deployment* (source file in the solana-com repository).
    <https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/programs/program-deployment.mdx>

Terms are explained in the [Shiba Classic glossary](https://shibaclassic.io/en/glossary/). The blog series
"Quantum, AI and crypto" is on [shibaclassic.io](https://shibaclassic.io/en/blog/).

## Licence

Text: [CC BY 4.0](../LICENSE). Credit Shiba Classic and link this page. Code excerpts from
keymesh-treasury are under its [Apache-2.0 licence](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/LICENSE).
