import { AnimatePresence, motion } from 'motion/react';
import type { LogEntry } from '../state/store';

const KIND_STYLE: Record<LogEntry['kind'], { color: string; symbol: string }> = {
  genesis: { color: 'text-accent-lime', symbol: '+' },
  rotate: { color: 'text-accent-cyan', symbol: '↻' },
  capture: { color: 'text-accent-rust', symbol: '!' },
  sign: { color: 'text-ink-100', symbol: '~' },
  verify: { color: 'text-accent-lime', symbol: '✓' },
  attack: { color: 'text-accent-rust', symbol: '⚠' },
  reset: { color: 'text-ink-400', symbol: '×' },
  pqGenesis: { color: 'text-accent-cyan', symbol: 'PQ' },
  pqSign: { color: 'text-ink-100', symbol: 'pq~' },
  pqVerify: { color: 'text-accent-lime', symbol: 'pq✓' },
  autoRotate: { color: 'text-accent-cyan', symbol: 'A↻' },
};

interface EventLogPanelProps {
  log: LogEntry[];
}

export function EventLogPanel({ log }: EventLogPanelProps) {
  return (
    <section className="relative flex h-full min-h-[420px] flex-col rounded-xl border border-ink-700 bg-ink-900/40 p-5">
      <div className="mb-3 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-ink-100">activity</h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          newest first
        </span>
      </div>

      <div className="relative flex-1 overflow-hidden rounded-md border border-ink-800 bg-ink-950/60">
        <div className="absolute inset-0 overflow-y-auto p-3 font-mono text-[11px]">
          <AnimatePresence initial={false}>
            {log.length === 0 ? (
              <p className="text-ink-500">waiting for first event…</p>
            ) : (
              log.map((entry) => {
                const s = KIND_STYLE[entry.kind];
                return (
                  <motion.div
                    key={entry.id}
                    layout
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.2 }}
                    className="mb-2 flex gap-3"
                  >
                    <span className="shrink-0 text-ink-500">
                      [e{String(entry.epoch).padStart(2, '0')}]
                    </span>
                    <span className={`shrink-0 ${s.color}`}>{s.symbol}</span>
                    <div className="min-w-0">
                      <p className="text-ink-200">{entry.message}</p>
                      {entry.detail && (
                        <p className="mt-0.5 break-all text-ink-500">{entry.detail}</p>
                      )}
                    </div>
                  </motion.div>
                );
              })
            )}
          </AnimatePresence>
        </div>
      </div>
    </section>
  );
}
