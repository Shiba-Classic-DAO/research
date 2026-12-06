interface HeaderProps {
  epoch: number;
  parties: number;
  hasWallet: boolean;
  autoRotateInterval: number | null;
  autoRotateCountdown: number;
}

export function Header({ epoch, parties, hasWallet, autoRotateInterval, autoRotateCountdown }: HeaderProps) {
  return (
    <header className="relative border-b border-ink-700/60 bg-ink-950/80 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl items-end justify-between gap-6 px-8 py-5">
        <div className="flex items-baseline gap-4">
          <h1 className="font-serif text-3xl italic tracking-tight text-ink-100">
            keymesh
          </h1>
          <span className="hidden font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400 sm:inline">
            proactive share rotation · poc
          </span>
        </div>

        <div className="flex items-center gap-6 font-mono text-[11px] uppercase tracking-widest text-ink-300">
          <Pill label="scheme" value="secp256k1 / ECDSA" />
          <Pill label="parties" value={String(parties)} />
          <Pill label="epoch" value={String(epoch)} highlight={hasWallet} />
          {hasWallet && autoRotateInterval != null && (
            <span className="flex items-center gap-1.5 rounded border border-accent-cyan/30 bg-accent-cyan/10 px-2 py-0.5 text-accent-cyan">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent-cyan" />
              auto {autoRotateCountdown}s
            </span>
          )}
          <StatusDot live={hasWallet} />
        </div>
      </div>
    </header>
  );
}

function Pill({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <span className="flex items-center gap-2">
      <span className="text-ink-500">{label}</span>
      <span className={highlight ? 'text-accent-lime' : 'text-ink-100'}>{value}</span>
    </span>
  );
}

function StatusDot({ live }: { live: boolean }) {
  return (
    <span className="flex items-center gap-2">
      <span
        className={`block h-2 w-2 rounded-full ${
          live ? 'bg-accent-lime animate-pulse-soft' : 'bg-ink-500'
        }`}
      />
      <span className="text-ink-400">{live ? 'live' : 'idle'}</span>
    </span>
  );
}
