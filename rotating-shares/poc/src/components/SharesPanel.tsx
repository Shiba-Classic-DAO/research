import { AnimatePresence, motion } from 'motion/react';
import type { CapturedShare } from '../state/store';
import type { SharedWallet } from '../lib/crypto';
import { scalarToHex } from '../lib/crypto';

interface SharesPanelProps {
  wallet: SharedWallet | null;
  captured: CapturedShare[];
  currentEpoch: number;
  onCapture: (index: number) => void;
  justRotated: boolean;
}

export function SharesPanel({
  wallet,
  captured,
  currentEpoch,
  onCapture,
  justRotated,
}: SharesPanelProps) {
  if (!wallet) return null;

  return (
    <section className="relative">
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-ink-100">
          shares <span className="text-ink-400">— {wallet.parties} parties</span>
        </h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          Σ shares ≡ d (mod n)
        </span>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {wallet.shares.map((share, i) => {
          const captures = captured.filter((c) => c.partyIndex === i);
          const latestCapture = captures[captures.length - 1];
          const isStale = latestCapture !== undefined && latestCapture.epoch < currentEpoch;
          const isFreshCapture =
            latestCapture !== undefined && latestCapture.epoch === currentEpoch;

          return (
            <PartyCard
              key={i}
              index={i}
              shareHex={scalarToHex(share)}
              isStaleCaptured={isStale}
              isFreshCaptured={isFreshCapture}
              onCapture={() => onCapture(i)}
              justRotated={justRotated}
            />
          );
        })}
      </div>
    </section>
  );
}

interface PartyCardProps {
  index: number;
  shareHex: string;
  isStaleCaptured: boolean;
  isFreshCaptured: boolean;
  onCapture: () => void;
  justRotated: boolean;
}

function PartyCard({
  index,
  shareHex,
  isStaleCaptured,
  isFreshCaptured,
  onCapture,
  justRotated,
}: PartyCardProps) {
  const borderClass = isFreshCaptured
    ? 'glow-rust border-accent-rust/60'
    : isStaleCaptured
    ? 'border-ink-700 border-dashed'
    : justRotated
    ? 'glow-lime border-accent-lime/40'
    : 'border-ink-700';

  return (
    <motion.div
      layout
      className={`relative overflow-hidden rounded-lg border bg-ink-900/60 p-4 transition-colors ${borderClass}`}
    >
      {/* corner ticks */}
      <span className="absolute left-1.5 top-1.5 h-2 w-2 border-l border-t border-ink-500/70" />
      <span className="absolute right-1.5 top-1.5 h-2 w-2 border-r border-t border-ink-500/70" />
      <span className="absolute bottom-1.5 left-1.5 h-2 w-2 border-b border-l border-ink-500/70" />
      <span className="absolute bottom-1.5 right-1.5 h-2 w-2 border-b border-r border-ink-500/70" />

      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="font-mono text-[10px] uppercase tracking-[0.25em] text-ink-400">
            party
          </span>
          <span className="font-serif text-2xl italic text-ink-100">{index + 1}</span>
        </div>
        {isFreshCaptured && (
          <span className="rounded-sm bg-accent-rust/20 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-widest text-accent-rust">
            captured
          </span>
        )}
        {isStaleCaptured && !isFreshCaptured && (
          <span className="rounded-sm bg-ink-700/60 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-widest text-ink-400">
            stale
          </span>
        )}
      </div>

      <div className="relative h-14 overflow-hidden">
        <AnimatePresence mode="popLayout">
          <motion.p
            key={shareHex}
            initial={{ y: -16, opacity: 0, filter: 'blur(4px)' }}
            animate={{ y: 0, opacity: 1, filter: 'blur(0px)' }}
            exit={{ y: 16, opacity: 0, filter: 'blur(4px)' }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
            className="absolute inset-0 break-all font-mono text-[11px] leading-relaxed text-ink-200"
          >
            <span className="text-ink-500">0x</span>
            {shareHex.slice(0, 24)}
            <span className="text-ink-500">…{shareHex.slice(-12)}</span>
          </motion.p>
        </AnimatePresence>
      </div>

      <button
        type="button"
        onClick={onCapture}
        className="mt-3 w-full rounded border border-ink-700 bg-ink-800/60 px-2 py-1.5 font-mono text-[10px] uppercase tracking-widest text-ink-300 transition hover:border-accent-rust/60 hover:text-accent-rust"
      >
        capture share
      </button>
    </motion.div>
  );
}
