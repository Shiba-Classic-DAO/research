import type { SharedWallet } from '../lib/crypto';

interface ControlsPanelProps {
  wallet: SharedWallet | null;
  parties: number;
  autoRotateInterval: number | null;
  autoRotateCountdown: number;
  onGenerate: (parties: number) => void;
  onRotate: () => void;
  onReset: () => void;
  onSetAutoRotate: (seconds: number | null) => void;
}

export function ControlsPanel({
  wallet,
  parties,
  autoRotateInterval,
  autoRotateCountdown,
  onGenerate,
  onRotate,
  onReset,
  onSetAutoRotate,
}: ControlsPanelProps) {
  return (
    <section className="rounded-xl border border-ink-700 bg-ink-900/40 p-5">
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-ink-100">controls</h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          actions
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        {!wallet ? (
          <div className="flex items-center gap-2">
            <PartyPicker selected={parties} onSelect={onGenerate} />
          </div>
        ) : (
          <>
            <PrimaryButton onClick={onRotate}>rotate shares</PrimaryButton>
            <SecondaryButton onClick={onReset}>reset</SecondaryButton>
            <AutoRotatePicker
              interval={autoRotateInterval}
              countdown={autoRotateCountdown}
              onChange={onSetAutoRotate}
            />
          </>
        )}
      </div>

      {wallet && (
        <p className="mt-4 font-mono text-[11px] leading-relaxed text-ink-400">
          rotation generates random δ<sub>i</sub> with Σδ<sub>i</sub> ≡ 0 (mod n) and applies one
          to each share. the reconstructed secret is invariant, the individual shares are fresh.
        </p>
      )}
    </section>
  );
}

function AutoRotatePicker({
  interval,
  countdown,
  onChange,
}: {
  interval: number | null;
  countdown: number;
  onChange: (seconds: number | null) => void;
}) {
  const options = [null, 10, 30, 60] as const;
  return (
    <div className="flex items-center gap-2">
      <span className="font-mono text-[10px] uppercase tracking-[0.25em] text-ink-400">
        auto
      </span>
      <div className="flex overflow-hidden rounded-md border border-ink-700">
        {options.map((sec) => (
          <button
            key={sec ?? 'off'}
            type="button"
            onClick={() => onChange(sec)}
            className={`px-2.5 py-1.5 font-mono text-[10px] transition ${
              interval === sec
                ? 'bg-accent-lime text-ink-950'
                : 'bg-ink-900 text-ink-300 hover:text-ink-100'
            }`}
          >
            {sec == null ? 'off' : `${sec}s`}
          </button>
        ))}
      </div>
      {interval != null && (
        <span className="font-mono text-[10px] uppercase tracking-widest text-accent-cyan">
          next in {countdown}s
        </span>
      )}
    </div>
  );
}

function PrimaryButton({ children, onClick }: { children: React.ReactNode; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="group relative overflow-hidden rounded-md bg-accent-lime px-5 py-2.5 font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-ink-950 transition hover:bg-accent-lime/90"
    >
      <span className="relative z-10">{children}</span>
    </button>
  );
}

function SecondaryButton({
  children,
  onClick,
}: {
  children: React.ReactNode;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="rounded-md border border-ink-700 bg-ink-900 px-5 py-2.5 font-mono text-[11px] uppercase tracking-[0.2em] text-ink-200 transition hover:border-ink-500 hover:text-ink-100"
    >
      {children}
    </button>
  );
}

function PartyPicker({ selected, onSelect }: { selected: number; onSelect: (n: number) => void }) {
  const options = [2, 3, 4, 5];
  return (
    <div className="flex items-center gap-3">
      <span className="font-mono text-[10px] uppercase tracking-[0.25em] text-ink-400">
        parties
      </span>
      <div className="flex overflow-hidden rounded-md border border-ink-700">
        {options.map((n) => (
          <button
            key={n}
            type="button"
            onClick={() => onSelect(n)}
            className={`px-3 py-2 font-mono text-xs transition ${
              n === selected
                ? 'bg-accent-lime text-ink-950'
                : 'bg-ink-900 text-ink-300 hover:text-ink-100'
            }`}
          >
            {n}
          </button>
        ))}
      </div>
      <button
        type="button"
        onClick={() => onSelect(selected)}
        className="ml-2 rounded-md bg-accent-lime px-5 py-2 font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-ink-950 transition hover:bg-accent-lime/90"
      >
        generate wallet
      </button>
    </div>
  );
}
