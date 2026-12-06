import { bytesPretty } from '../lib/crypto';
import type { SharedWallet } from '../lib/crypto';

interface WalletPanelProps {
  wallet: SharedWallet | null;
  epoch: number;
}

export function WalletPanel({ wallet, epoch }: WalletPanelProps) {
  if (!wallet) {
    return (
      <section className="relative overflow-hidden rounded-xl border border-dashed border-ink-700 bg-ink-900/40 p-10 text-center">
        <p className="font-serif text-2xl italic text-ink-300">no wallet yet</p>
        <p className="mt-2 font-mono text-xs uppercase tracking-[0.25em] text-ink-500">
          press “generate wallet” to begin
        </p>
      </section>
    );
  }

  const pubHex = bytesPretty(wallet.publicKey);

  return (
    <section className="relative overflow-hidden rounded-xl border border-ink-700 bg-gradient-to-br from-ink-900 to-ink-950 p-8">
      {/* decorative scanlines */}
      <div className="pointer-events-none absolute inset-0 opacity-[0.05] hex-grid" />
      <div className="pointer-events-none absolute -left-10 -top-10 h-48 w-48 rounded-full bg-accent-lime/10 blur-3xl" />

      <div className="relative grid gap-8 lg:grid-cols-[1fr_auto] lg:items-center">
        <div className="min-w-0">
          <div className="flex items-baseline gap-3">
            <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
              wallet address
            </span>
            <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-accent-lime">
              stable since epoch 0
            </span>
          </div>

          <p className="mt-3 break-all font-mono text-xl font-medium text-ink-100 sm:text-2xl">
            {wallet.address}
          </p>

          <div className="mt-6 grid gap-2">
            <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
              compressed public key (33 bytes)
            </span>
            <p className="break-all font-mono text-xs text-ink-300 sm:text-sm">
              {pubHex}
            </p>
          </div>
        </div>

        <div className="flex flex-col items-end gap-4 border-l border-ink-700/60 pl-8">
          <Stat label="current epoch" value={String(epoch)} accent="lime" />
          <Stat label="parties" value={String(wallet.parties)} />
          <Stat label="primitive" value="ECDSA" />
        </div>
      </div>
    </section>
  );
}

function Stat({ label, value, accent }: { label: string; value: string; accent?: 'lime' }) {
  return (
    <div className="text-right">
      <p className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
        {label}
      </p>
      <p
        className={`font-serif text-4xl italic ${
          accent === 'lime' ? 'text-accent-lime' : 'text-ink-100'
        }`}
      >
        {value}
      </p>
    </div>
  );
}
