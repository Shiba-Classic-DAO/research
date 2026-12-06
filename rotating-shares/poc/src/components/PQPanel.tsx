import { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import type { PQWallet, PQSigningRecord } from '../state/store';
import { bytesPretty } from '../lib/crypto';

interface PQPanelProps {
  pqWallet: PQWallet | null;
  lastPQSigning: PQSigningRecord | null;
  onInit: () => void;
  onSign: (message: string) => void;
  onReset: () => void;
}

export function PQPanel({ pqWallet, lastPQSigning, onInit, onSign, onReset }: PQPanelProps) {
  const [message, setMessage] = useState('post-quantum contract update');

  return (
    <section className="rounded-xl border border-accent-cyan/30 bg-gradient-to-br from-ink-900 to-ink-950 p-5">
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-accent-cyan">post-quantum</h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          ML-DSA-65 · CRYSTALS-Dilithium
        </span>
      </div>

      {!pqWallet ? (
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onInit}
            className="rounded-md bg-accent-cyan px-5 py-2.5 font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-ink-950 transition hover:bg-accent-cyan/90"
          >
            generate PQ wallet
          </button>
          <p className="max-w-xs font-mono text-[11px] leading-relaxed text-ink-400">
            single-party ML-DSA for side-by-side comparison. threshold sharing of lattice secrets is
            active research.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid gap-2">
            <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
              PQ address hash
            </span>
            <p className="break-all font-mono text-sm text-ink-100">{pqWallet.publicKeyHash}</p>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              type="text"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="message to sign"
              className="flex-1 rounded-md border border-ink-700 bg-ink-950 px-4 py-2.5 font-mono text-sm text-ink-100 placeholder:text-ink-500 focus:border-accent-cyan focus:outline-none"
            />
            <button
              type="button"
              onClick={() => onSign(message)}
              disabled={!message}
              className="rounded-md bg-accent-cyan px-5 py-2.5 font-mono text-[11px] uppercase tracking-[0.2em] text-ink-950 transition hover:bg-accent-cyan/90 disabled:cursor-not-allowed disabled:bg-ink-700 disabled:text-ink-500"
            >
              sign PQ
            </button>
            <button
              type="button"
              onClick={onReset}
              className="rounded-md border border-ink-700 bg-ink-900 px-4 py-2.5 font-mono text-[11px] uppercase tracking-[0.2em] text-ink-200 transition hover:border-ink-500 hover:text-ink-100"
            >
              reset
            </button>
          </div>

          <AnimatePresence mode="wait">
            {lastPQSigning && (
              <motion.div
                key={lastPQSigning.signedAt}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.25 }}
                className="space-y-3 rounded-md border border-ink-700/60 bg-ink-950/40 p-4"
              >
                <Row label="message" value={lastPQSigning.message} mono={false} />
                <Row
                  label="signature (ML-DSA-65)"
                  value={bytesPretty(lastPQSigning.signature)}
                />
                <div className="flex items-center justify-between border-t border-ink-700/40 pt-3">
                  <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
                    verification
                  </span>
                  <span
                    className={`font-mono text-xs font-medium uppercase tracking-widest ${
                      lastPQSigning.valid ? 'text-accent-lime' : 'text-accent-rust'
                    }`}
                  >
                    {lastPQSigning.valid ? '✓ valid' : '✗ invalid'}
                  </span>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      )}
    </section>
  );
}

function Row({ label, value, mono = true }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="grid gap-1">
      <span className="font-mono text-[10px] uppercase tracking-[0.25em] text-ink-400">{label}</span>
      <p className={`break-all ${mono ? 'font-mono text-[11px]' : 'text-sm'} text-ink-200`}>
        {value}
      </p>
    </div>
  );
}
