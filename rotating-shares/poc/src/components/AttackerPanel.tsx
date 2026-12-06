import { secp256k1 } from '@noble/curves/secp256k1';
import { sha256 } from '@noble/hashes/sha2';
import type { CapturedShare, SharedWallet } from '../state/store';
import { attackerReconstruction, scalarToHex } from '../lib/crypto';

interface AttackerPanelProps {
  wallet: SharedWallet | null;
  captured: CapturedShare[];
  currentEpoch: number;
}

function bytesToHex(b: Uint8Array): string {
  return Array.from(b)
    .map((x) => x.toString(16).padStart(2, '0'))
    .join('');
}

function scalarBytes(s: bigint): Uint8Array {
  const hex = s.toString(16).padStart(64, '0');
  const out = new Uint8Array(32);
  for (let i = 0; i < 32; i++) out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  return out;
}

export function AttackerPanel({ wallet, captured, currentEpoch }: AttackerPanelProps) {
  if (!wallet || captured.length === 0) return null;

  const analyses = captured.map((cap) => {
    const fake = attackerReconstruction(cap.share, cap.partyIndex, wallet.shares);
    let derivedAddress = '— invalid scalar —';
    let matchesWallet = false;
    try {
      const pub = secp256k1.getPublicKey(scalarBytes(fake), true);
      const addr = '0x' + bytesToHex(sha256(pub).slice(0, 20));
      derivedAddress = addr;
      matchesWallet = addr === wallet.address;
    } catch {
      /* invalid scalar — demonstrates failure too */
    }
    return { cap, fake, derivedAddress, matchesWallet };
  });

  return (
    <section className="relative overflow-hidden rounded-xl border border-accent-rust/40 bg-gradient-to-br from-ink-900 to-ink-950 p-5">
      <div className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-accent-rust/10 blur-3xl" />

      <div className="relative mb-4 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-accent-rust">adversary view</h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          what could an attacker do with captured shares?
        </span>
      </div>

      <div className="relative space-y-3">
        {analyses.map((a, i) => {
          const isStale = a.cap.epoch < currentEpoch;
          return (
            <div
              key={i}
              className="rounded-md border border-ink-700/60 bg-ink-950/60 p-4 font-mono text-[11px]"
            >
              <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
                <span className="text-[9px] uppercase tracking-widest text-ink-400">captured</span>
                <span className="text-ink-100">party {a.cap.partyIndex + 1}</span>
                <span className="text-ink-500">@ epoch {a.cap.epoch}</span>
                <span className="text-ink-500">·</span>
                <span className="text-[9px] uppercase tracking-widest text-ink-400">now</span>
                <span className="text-ink-100">epoch {currentEpoch}</span>
              </div>
              <div className="mt-3 grid gap-1">
                <span className="text-[9px] uppercase tracking-widest text-ink-400">
                  reconstruction using stale share
                </span>
                <p className="break-all text-ink-200">
                  <span className="text-ink-500">d&apos; = </span>
                  0x{scalarToHex(a.fake).slice(0, 32)}…
                </p>
                <div className="mt-1 flex flex-wrap items-baseline gap-2">
                  <span className="text-[9px] uppercase tracking-widest text-ink-400">
                    derived address
                  </span>
                  <span className={isStale ? 'text-accent-rust' : 'text-ink-200'}>
                    {a.derivedAddress.slice(0, 16)}…
                  </span>
                  {isStale && !a.matchesWallet && (
                    <span className="rounded-sm bg-accent-rust/20 px-1.5 py-0.5 text-[9px] uppercase tracking-widest text-accent-rust">
                      does not match wallet
                    </span>
                  )}
                  {!isStale && (
                    <span className="rounded-sm bg-accent-amber/20 px-1.5 py-0.5 text-[9px] uppercase tracking-widest text-accent-amber">
                      fresh · rotate to invalidate
                    </span>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <p className="relative mt-4 font-mono text-[11px] leading-relaxed text-ink-400">
        the attacker holds a snapshot from a past epoch. after rotation, plugging that snapshot
        back into the current set produces a different scalar — and thus a different public key
        and address. without compromising <em>all</em> parties within the <em>same</em> epoch,
        the captured material is useless.
      </p>
    </section>
  );
}
