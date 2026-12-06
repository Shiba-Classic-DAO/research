import { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import type { SharedWallet, SigningRecord } from '../state/store';
import { bytesPretty } from '../lib/crypto';

interface SigningPanelProps {
  wallet: SharedWallet | null;
  lastSigning: SigningRecord | null;
  onSign: (message: string) => void;
}

export function SigningPanel({ wallet, lastSigning, onSign }: SigningPanelProps) {
  const [message, setMessage] = useState('transfer 1 BTC to alice');

  if (!wallet) return null;

  return (
    <section className="rounded-xl border border-ink-700 bg-ink-900/40 p-5">
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-ink-100">signing</h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          poc reconstructs · prod would mpc
        </span>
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
          sign
        </button>
      </div>

      <AnimatePresence mode="wait">
        {lastSigning && (
          <motion.div
            key={lastSigning.signedAt}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="mt-4 space-y-3 rounded-md border border-ink-700/60 bg-ink-950/40 p-4"
          >
            <Row label="message" value={lastSigning.message} mono={false} />
            <Row label="message hash (sha256)" value={bytesPretty(lastSigning.result.messageHash)} />
            <Row label="signature (compact, 64 b)" value={bytesPretty(lastSigning.result.signature)} />
            <div className="flex items-center justify-between border-t border-ink-700/40 pt-3">
              <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
                verification against stable public key
              </span>
              <span
                className={`font-mono text-xs font-medium uppercase tracking-widest ${
                  lastSigning.valid ? 'text-accent-lime' : 'text-accent-rust'
                }`}
              >
                {lastSigning.valid ? '✓ valid' : '✗ invalid'}
              </span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  );
}

function Row({ label, value, mono = true }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="grid gap-1">
      <span className="font-mono text-[10px] uppercase tracking-[0.25em] text-ink-400">
        {label}
      </span>
      <p
        className={`break-all ${
          mono ? 'font-mono text-[11px]' : 'text-sm'
        } text-ink-200`}
      >
        {value}
      </p>
    </div>
  );
}
