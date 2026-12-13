# Post-quantum readiness of a community token: what works today, what waits, and on what

**Label: Concept, not an audit.** As of 13 December 2026. An inventory of the contracts and
programs Shiba Classic runs or plans to run, measured on chain. Nothing here has been reviewed by
a third party. This is not investment advice.

## In short

- We list every contract and program Shiba Classic runs or plans to run: five on Ethereum
  mainnet, five on the Sepolia testnet, six on Solana Devnet. For each one we measured who holds
  power over it and whether its code checks a signature itself.
- A large quantum computer would break the signatures of keys whose public key is visible
  (ECDSA on Ethereum, Ed25519 on Solana). Hash functions hold. Nothing here is urgent: no such
  machine exists, and the forecasts reach from the early 2030s to around 2040.
- **One property decides the roadmap.** Either a contract's power sits at an *address that can be
  replaced*, or the contract *checks a classical signature in its own code*. The first kind can
  move to a post-quantum account later without a redeploy. The second kind must be changed before
  it is deployed, or it stays classical for as long as it lives.
- **On mainnet today**, nobody can change the token's rules (ownership renounced, fees fixed at
  0) and it checks no signature. Its holders depend on Ethereum's own migration. The DAO can upgrade itself, so it can
  follow later. Its voting token `gSHIBC` checks ECDSA signatures in its own code
  (`permit`, `delegateBySig`) and cannot be upgraded. Its supply was 0 on 13 December 2026.
- **Before mainnet**, three things can be done now: make the signed checkout accept a
  replaceable signer, put every admin role behind a contract account instead of a single key, and
  turn the bridge's rate limits into real limits.
- **What waits** on others: post-quantum accounts on Ethereum and Solana, post-quantum verifiers
  for LayerZero messages, and affordable post-quantum signature checks inside Solana programs.
- The roadmap at the end has conditions, not dates: each step happens when its precondition is
  met.

## 1. Scope and method

All reads were taken on 13 December 2026, read only, with a control probe each (section 10).
Block heights: Ethereum mainnet 26 620 149, Sepolia 12 327 908, Solana Devnet slot 532 562 711.

We sort the contracts into three groups:

1. **Live on mainnet:** the SHIBC token, its Uniswap V2 pool, the Aragon DAO with its
   TokenVoting plugin, and the voting token `gSHIBC`. Also one key that acts like a contract: the
   wallet that holds the name `shibc.eth`.
2. **On testnet, planned for mainnet:** the bridge (an OFT adapter on Ethereum, an OFT program on
   Solana, and the LayerZero verifiers between them), the `IncomeRouter`, the `ClaimVault`, and
   two checkout contracts.
3. **Protocol programs on Solana:** the five programs of the threshold protocol (vault,
   marketplace, NFT rental, game assets, transfer hook). We describe them only by what anyone can
   measure on Devnet.

Out of scope: the keys of individual holders. They depend on what Ethereum and Solana decide,
not on us. Section 5 says what those chains plan.

## 2. Threat model

- From a time `T_q` on, an attacker can compute the private key of any ECDSA or Ed25519 public
  key that is visible. Google Quantum AI estimates that breaking the elliptic-curve problem behind
  ECDSA needs fewer than 1 200 logical qubits and 90 million Toffoli gates, which could run on
  fewer than 500 000 physical qubits "in a few minutes" [1].
- On Ethereum an address is a hash of the public key. The public key becomes visible with the
  first transaction the key signs. On Solana the address *is* the public key.
- Hash functions hold. Against Grover's algorithm a 256-bit hash keeps about 128 bits of
  preimage security. A program-derived address on Solana has no private key at all.
- Ethereum and Solana keep running. When they retire the old signatures is their decision. The
  dangerous interval is between `T_q` and that retirement.
- A multisig of classical keys raises the attacker's cost by the number of keys it must break. It
  does not change the kind of attack. We count it as damage control, not as protection.

## 3. The deciding property

A contract can depend on classical signatures in two ways.

**Power at a replaceable address.** `Ownable2Step`, the Aragon permission system and the Solana
program upgrade authority all store *an address*. The contract checks only that the caller is
that address. The chain checks the caller's signature. When the chain supports post-quantum
accounts, the address can be handed to one, with one call, and the contract does not change.

**A signature check in the contract's own code.** A contract that calls `ecrecover` (or a library
around it) decides itself which signature counts. A chain upgrade does not reach it. Ethereum's
draft for retiring secp256k1 states this limit directly: it "does not protect contracts that
implement ECDSA verification independently" [2]. Such a contract stays classical until its code
changes. If it cannot be upgraded, it stays classical for good.

This gives each contract one of four states:

| state | meaning |
| --- | --- |
| **nothing to break** | no privileged role and no signature check |
| **can follow** | power at a replaceable address |
| **must change before deploy** | own signature check, not yet deployed |
| **fixed classical** | own signature check, deployed, cannot be upgraded |

## 4. Inventory

### 4.1 Live on Ethereum mainnet

| contract | measured | own signature check | state |
| --- | --- | --- | --- |
| SHIBC token `0x9562…a8B8` | `owner()` = zero address (renounced); `BuyFee` = `SellFee` = 0; one leftover role, `deployerWallet` (the original deployer, not the project), may sweep ETH and tokens held by the token contract's own address; it held 0 of both | none: no `permit`, `nonces` or `DOMAIN_SEPARATOR` in the deployed code | **nothing to break** in its rules |
| Uniswap V2 pool `0x236A…813b` | `token0()` = SHIBC; LP supply 30 983 866.77; all but 1 000 base units at `0x…dEaD`, the 1 000 at the zero address | `permit` with `ecrecover` (standard V2 pool) | **nothing to break in practice**: no key holds LP tokens |
| Aragon DAO `0x1862…5498` | EIP-1967 proxy (implementation slot set). Only the DAO itself holds `ROOT` and `UPGRADE_DAO`; the voting plugin holds `EXECUTE`; the creator wallet holds none of the three. All twelve grants since creation came in the creation block, and the three temporary `ROOT` grants to Aragon's setup contracts were revoked in the same block | none of its own for votes | **can follow** (upgrades by its own vote) |
| TokenVoting `0x9679…1FFe` | EIP-1967 proxy; support 51 %, participation 40 %, proposer minimum 200 billion `gSHIBC`, 3 days minimum; one proposal so far | votes arrive as ordinary transactions | **can follow** |
| `gSHIBC` `0x70ab…dde7` | EIP-1167 clone (45 bytes) of an implementation that carries `permit` (`0xd505accf`) and `delegateBySig` (`0xc3cda520`); `DOMAIN_SEPARATOR` answers; supply 0 | yes, ECDSA in `permit` and `delegateBySig` | **fixed classical** |

What this means:

- **The token is as safe as Ethereum makes its holders.** Nobody can change its rules, and it
  trusts only the chain's signature check. When Ethereum migrates, every balance migrates with
  it. The one leftover role is a classical key outside the project. A quantum attacker who broke
  it could take only what someone sends to the token contract's own address by mistake; on
  13 December 2026 that was nothing.
- **The DAO can follow** because it can upgrade itself and install other plugins by vote.
- **`gSHIBC` cannot follow.** Its code accepts an ECDSA signature for an approval or a
  delegation of voting power. Between `T_q` and Ethereum's retirement of secp256k1, an attacker
  could forge both for any holder whose public key is visible. After the retirement these calls
  simply fail. On 13 December 2026 the risk was zero, because the supply of `gSHIBC` was 0. The way
  out is a new voting token without signature-based functions, installed by a DAO vote, before
  voting power matters.

One key belongs here as well: **the wallet holding `shibc.eth`** controls where the name
points. A forged signature could point it at a copy built for phishing. The name can be moved
to a contract account: **can follow**.

### 4.2 On testnet, planned for mainnet

| contract | measured | own signature check | state |
| --- | --- | --- | --- |
| OFT adapter V2 (Sepolia) `0xA8b7…Da9B` | owner = delegate = one key (code size 0); `pause`, `recoverEscrow` after a 24 h pause; rate limits for Solana all 0, which means *off* (`SHIBCOFTAdapterV2.sol:253`) | none | **can follow** |
| LayerZero verifiers (DVNs) | LayerZero Labs 2 of 4, Paxos 1 of 1, P2P 1 of 1 | yes, `ECDSA.tryRecover` in LayerZero's `MultiSig.sol:104` [3] | not ours; **must change on their side** |
| OFT program (Solana) `dK89…8cR` | admin = freeze authority = upgrade authority = one key; pauser roles unset | none | **can follow** |
| `IncomeRouter` (Sepolia) `0x2020…fdD5` | `Ownable2Step`, owner = the same Sepolia key | none | **can follow** |
| `ClaimVault` (Sepolia) `0x1aE0…4E0c` | `Ownable2Step`, owner = the same Sepolia key | none | **can follow** |
| `ShibcCheckout` (Sepolia) `0x5414…Fe03` | no owner, no admin; token and recipient immutable | none | **nothing to break** |
| `ShibcCheckoutSigned` (Sepolia) `0x2B45…aD15` | no owner, no upgrade; the app key is derived from the signer | yes, `ECDSA.tryRecover` (`ShibcCheckoutSigned.sol:124`) | **must change before deploy** |

A side observation: on `IncomeRouter` and `ClaimVault`, `pendingOwner()` equals `owner()`. It
does no harm, but a pending owner should be empty before mainnet.

**`ShibcCheckoutSigned` is the clearest case in this paper.** An app signs a price quote, the
buyer pays against it, and the contract checks the quote with `ecrecover`. If it goes to mainnet
like this, its quotes stay classical for its whole life. A contained change avoids it (it still
runs our full audit pipeline, like every contract): verify the
quote through OpenZeppelin's `SignatureChecker`, which accepts both an ordinary key and a contract
account that implements ERC-1271. A contract account can later check any scheme, including a
post-quantum one, and the checkout does not change.

### 4.3 Protocol programs on Solana

All five programs and the OFT program are upgradeable, and all six share one upgrade authority, a
single key (measured on Devnet). Whoever holds the upgrade authority can replace a program's code,
and with it every role stored inside the program. So every role in these programs can follow: an
upgrade can hand it to a post-quantum account once Solana offers one.

The same fact is the risk. One key decides about six programs. Today that is a convenience on a
test network. On mainnet it would be the largest single point of failure in the whole setup,
classical or quantum.

Some programs also need a second signer for certain actions, for example a key that attests a
price. Solana checks such a signer like any other: the transaction must carry its signature. It
can follow on the same path. Because it signs often, its public key is always visible, so it
should be among the first keys to move.

## 5. What the base chains plan, and what that leaves to us

- **Ethereum.** EIP-8425 (draft, 27 September 2026) would retire secp256k1 at a set time and let
  an owner who missed the migration prove knowledge of the wallet seed, keeping the address [2].
  For every holder of SHIBC, that covers the balance. It does not cover contracts with their own
  ECDSA check [2].
- **Solana.** Anza's plan of 3 December 2026 lets wallets register a commitment to post-quantum
  backup keys, with a first phase aimed at 31 March 2027 [4]. *We could read the plan only in
  secondary reports; the primary page refused our requests.*
- **Bridges.** ERC-8443 (draft, 14 October 2026) proposes a committee that signs bridge messages
  with LMS, a hash-based scheme [5]. LayerZero's current verifier contract checks ECDSA [3]. A
  post-quantum verifier is a change for LayerZero or a verifier operator, not for us. Our part is
  to choose such verifiers once they exist.
- **Stablecoins.** A survey of October 2026 reports that Circle plans to pause contracts on a
  chain that misses a deadline [6]. For a project without an issuer, that lever does not exist.
  The pause would have to be built in advance, which is what the bridge appendix discusses.

What remains ours, in short: the code of our own contracts, the keys and accounts that hold their
power, and the choice of verifiers.

## 6. What works today

1. **Nothing to break stays that way.** The token and the unsigned checkout need nothing.
2. **Remove own signature checks before deploy.** `ShibcCheckoutSigned` moves to
   `SignatureChecker` with ERC-1271 support. Any future contract that needs a signature does the
   same, or verifies a hash-based signature itself, which needs only a hash function and is
   possible today at a higher gas cost. The catch: a WOTS+ key may sign only once, and an LMS key
   must count its signatures, so the signer has to keep state.
3. **Put every admin role behind a contract account.** On Ethereum a multisig account as owner of
   the adapter, router and vault. On Solana a multisig program as upgrade authority and admin,
   with one account per role instead of one key for all six programs. Against a quantum attacker
   this only multiplies the work. Against today's attackers it helps fully, and it creates the one
   address that can later switch to post-quantum signers.
4. **Make the limits real.** Rate limits on the bridge that are on, not 0. A separate pause role.
   Timelocks on anything that moves funds. These bound the damage of any stolen key, classical or
   quantum.
5. **Keep public keys out of sight.** On Ethereum, a cold key that has never signed shows only
   its hash. Keys for rare actions should be fresh and used once where possible. On Solana this
   does not help, because the address is the public key.
6. **Retire `gSHIBC` before it matters.** While its supply is 0, a DAO vote can install a voting
   token without `permit` and `delegateBySig` at no cost to anyone.

## 7. What does not work yet, and why

| risk | what closes it | status on 13 December 2026 | who decides |
| --- | --- | --- | --- |
| holder keys on Ethereum | protocol-level retirement and recovery | EIP-8425, draft [2] | Ethereum |
| holder keys on Solana | key registry, post-quantum accounts | plan with a first phase aimed at 31 March 2027 [4] (secondary) | Solana / Anza |
| forged bridge messages | post-quantum DVNs | ERC-8443 draft [5]; LayerZero's DVN checks ECDSA [3] | LayerZero, DVN operators |
| admin and upgrade keys | post-quantum signers behind the admin account | possible on Ethereum through contract accounts at a gas cost; on Solana it waits for the registry or for an affordable in-program check | us, once the chains are ready |
| co-signing keys of the programs | a post-quantum account as signer | waits on Solana, as above | Solana, then us (first keys to move) |
| `gSHIBC` signatures | a new voting token | possible now, by DAO vote | the DAO |

## 8. Roadmap with conditions

Each step starts when its condition holds, not on a date.

| step | condition | what we do |
| --- | --- | --- |
| 0 | none, now | Keep this inventory and re-measure it quarterly. Clear the stale `pendingOwner`. |
| 1 | before any mainnet deploy of the bridge, router, vault or checkout | `ShibcCheckoutSigned` on `SignatureChecker`. Owner of every contract = a multisig account. Separate pause role. Rate limits on. One Solana account per role instead of one key for six programs. |
| 2 | before the DAO uses voting power | Replace `gSHIBC` by a voting token without signature-based functions, by DAO vote. |
| 3 | Ethereum offers post-quantum accounts or activates its retirement rule | Move the signers of every admin account to post-quantum. Check that no contract we run still depends on `ecrecover`. |
| 4 | Solana offers post-quantum accounts | Move the co-signing keys first, then the upgrade authority and every admin. |
| 5 | LayerZero or DVN operators offer post-quantum verifiers | Switch the bridge configuration to them. Until then, the seal in the appendix is an option for the interval. |

## 9. Open questions

1. Which post-quantum accounts will Solana offer, and can a key that co-signs often
   use them at the rate it signs today?
2. Will LayerZero offer a post-quantum DVN, or will it come from an independent operator?
3. Should `gSHIBC` be replaced now, while nobody holds it, even before the DAO decides anything
   else?
4. How should one key per role on Solana be organised without creating new single points of
   failure?
5. Is the seal in the appendix worth its complexity for a bridge that may launch only after the
   chains migrate?

## Appendix: the bridge seal, in brief

A lock-and-mint bridge holds tokens on one side and mints copies on the other. If the verifier
keys fall, an attacker can mint copies that nothing backs or release the locked pool. Today the
pause on each side belongs to one classical key, so whoever holds that key can also lift the
pause.

The seal is a stop for both ends that no classical key can trigger, lift or bypass. Anyone can
throw it with evidence that a classical key was broken (for example a spend from a canary
address whose key nobody knows). Once thrown, both ends stop. The way out is a one-time
hash-based key fixed at deploy time. It needs two preconditions: no upgrade path that a classical
key controls, and no owner function that can drain the pool.

Its limits: it cannot separate what was forged before it was thrown, and it does not replace
real rate limits. In this roadmap it is one option for step 5, not a requirement. If the bridge launches only after
the chains and the verifiers have migrated, it is not needed.

## 10. Sources

Read on 13 December 2026 unless marked otherwise.

1. Google Quantum AI: "Safeguarding cryptocurrency by disclosing quantum vulnerabilities
   responsibly". 31 March 2026.
   https://research.google/blog/safeguarding-cryptocurrency-by-disclosing-quantum-vulnerabilities-responsibly/
2. L. Guo: "EIP-8425: secp256k1 Retirement and Account Recovery". Draft, created 27 September
   2026. https://eips.ethereum.org/EIPS/eip-8425
3. LayerZero Labs: `MultiSig.sol`, LayerZero-v2, commit `9c741e7`,
   `packages/layerzero-v2/evm/messagelib/contracts/uln/dvn/MultiSig.sol`, lines 93-106.
   https://github.com/LayerZero-Labs/LayerZero-v2
4. Solana Foundation and Anza: "Solana is going post-quantum", 3 December 2026.
   https://solana.com/news/solana-is-going-post-quantum (*secondary*: the page answered HTTP 429;
   figures from
   https://solanacompass.com/news/anza-details-solanas-post-quantum-key-registry-and-a-falcon-512-prototype-that-averaged-18400-tps
   and https://crypto.news/solana-post-quantum-asset-protection-march-2027/)
5. Quantova Inc: "ERC-8443: Quantum Bridge Shield". Draft, created 14 October 2026.
   https://eips.ethereum.org/EIPS/eip-8443
6. P. Chatzigiannis, N. Alamati, S. Chakraborty, D. V. Le: "SoK: Stablecoins in the Quantum Era".
   arXiv 2610.02435, 1 October 2026. https://arxiv.org/abs/2610.02435
7. Shiba Classic: contract sources (`SHIBCOFTAdapterV2.sol`, `ShibcCheckoutSigned.sol`, `IncomeRouter.sol`, `ClaimVault.sol`).

**On-chain reads** (13 December 2026, read only, over public RPC endpoints):

- Ethereum mainnet: token `owner()` and code; pool `token0()`,
  `totalSupply()`, `balanceOf` of `0x…dEaD` and of the zero address, `DOMAIN_SEPARATOR()`; DAO
  and TokenVoting EIP-1967 slot, `hasPermission(ROOT)`, `supportThreshold()`,
  `minParticipation()`, `minProposerVotingPower()`, `minDuration()`, `proposalCount()`;
  token `BuyFee()`, `SellFee()`, `sellLimit()`, its own SHIBC and ETH balance, and the
  `deployerWallet` functions in its verified source; DAO `hasPermission` for `ROOT`, `EXECUTE`
  and `UPGRADE_DAO` (DAO, plugin, creator wallet) and all `Granted` and `Revoked` logs since
  the creation block 21 517 942; `gSHIBC` code,
  `DOMAIN_SEPARATOR()`, `totalSupply()`, `underlying()`, and the selectors in the
  implementation's code (control: `transfer` found the same way).
- Sepolia: `owner()` and `pendingOwner()` of adapter,
  router and vault; code size of the owner key (0) and of both checkouts.
- Solana Devnet: program and program-data accounts of all six
  programs (upgrade authority).

Controls: `token0()` of the mainnet pool returns the token address, so the endpoint answers for
contracts with code; `pendingOwner()` reverts on the adapter, which has no two-step ownership.

## Licence

Text: [CC BY 4.0](../LICENSE). Credit Shiba Classic and link this page. A concept, not an audit
and not investment advice.
