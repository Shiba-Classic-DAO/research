import { useEffect, useReducer } from 'react';
import { reducer, initialState } from './state/store';
import { Header } from './components/Header';
import { WalletPanel } from './components/WalletPanel';
import { SharesPanel } from './components/SharesPanel';
import { ControlsPanel } from './components/ControlsPanel';
import { SigningPanel } from './components/SigningPanel';
import { AttackerPanel } from './components/AttackerPanel';
import { EventLogPanel } from './components/EventLogPanel';
import { PQPanel } from './components/PQPanel';
import { AttackTimeline } from './components/AttackTimeline';

function App() {
  const [state, dispatch] = useReducer(reducer, undefined, () => initialState(4));

  // Clear the "justRotated" pulse after the animation has played
  useEffect(() => {
    if (!state.justRotated) return;
    const t = setTimeout(() => dispatch({ type: 'rotateAnimDone' }), 900);
    return () => clearTimeout(t);
  }, [state.justRotated]);

  // Auto-rotate countdown
  useEffect(() => {
    if (state.autoRotateInterval == null) return;
    const id = setInterval(() => dispatch({ type: 'tickAutoRotate' }), 1000);
    return () => clearInterval(id);
  }, [state.autoRotateInterval]);

  return (
    <div className="grain min-h-screen text-ink-100">
      <Header
        epoch={state.epoch}
        parties={state.parties}
        hasWallet={!!state.wallet}
        autoRotateInterval={state.autoRotateInterval}
        autoRotateCountdown={state.autoRotateCountdown}
      />

      <main className="relative z-10 mx-auto max-w-7xl px-8 py-8">
        <Intro />

        <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_360px]">
          <div className="space-y-6">
            <WalletPanel wallet={state.wallet} epoch={state.epoch} />

            <SharesPanel
              wallet={state.wallet}
              captured={state.captured}
              currentEpoch={state.epoch}
              onCapture={(idx) => dispatch({ type: 'capture', partyIndex: idx })}
              justRotated={state.justRotated}
            />

            <ControlsPanel
              wallet={state.wallet}
              parties={state.parties}
              autoRotateInterval={state.autoRotateInterval}
              autoRotateCountdown={state.autoRotateCountdown}
              onGenerate={(parties) => dispatch({ type: 'init', parties })}
              onRotate={() => dispatch({ type: 'rotate' })}
              onReset={() => dispatch({ type: 'reset' })}
              onSetAutoRotate={(seconds) => dispatch({ type: 'setAutoRotate', seconds })}
            />

            <SigningPanel
              wallet={state.wallet}
              lastSigning={state.lastSigning}
              onSign={(msg) => dispatch({ type: 'sign', message: msg })}
            />

            <PQPanel
              pqWallet={state.pqWallet}
              lastPQSigning={state.lastPQSigning}
              onInit={() => dispatch({ type: 'initPQ' })}
              onSign={(msg) => dispatch({ type: 'signPQ', message: msg })}
              onReset={() => dispatch({ type: 'resetPQ' })}
            />

            <AttackTimeline
              wallet={state.wallet}
              captured={state.captured}
              currentEpoch={state.epoch}
            />

            <AttackerPanel
              wallet={state.wallet}
              captured={state.captured}
              currentEpoch={state.epoch}
            />
          </div>

          <aside className="lg:sticky lg:top-6 lg:self-start">
            <EventLogPanel log={state.log} />
          </aside>
        </div>

        <Footer />
      </main>
    </div>
  );
}

function Intro() {
  return (
    <section className="relative mt-2 max-w-3xl">
      <p className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
        proactive secret sharing · poc
      </p>
      <h2 className="mt-3 font-serif text-4xl italic leading-tight text-ink-100 sm:text-5xl">
        a wallet whose address never changes —{' '}
        <span className="text-accent-lime">but whose private key does, constantly.</span>
      </h2>
      <p className="mt-4 max-w-2xl text-sm leading-relaxed text-ink-300">
        Each party holds an additive share of the private key{' '}
        <span className="font-mono text-ink-100">d</span>. On every rotation they exchange random
        deltas <span className="font-mono text-ink-100">δᵢ</span> with{' '}
        <span className="font-mono text-ink-100">Σδᵢ ≡ 0 (mod n)</span>. The secret{' '}
        <span className="font-mono text-ink-100">d = Σdᵢ</span> is invariant; the individual shares
        are fresh randomness with no algebraic relationship to the previous epoch. Capture one
        share at epoch t, miss the rotation, hold something useless.
      </p>
    </section>
  );
}

function Footer() {
  return (
    <footer className="mt-12 border-t border-ink-800 pt-6">
      <div className="flex flex-wrap items-center justify-between gap-3 font-mono text-[10px] uppercase tracking-[0.25em] text-ink-500">
        <span>
          keymesh · poc · <span className="text-ink-400">non-production</span>
        </span>
        <span className="text-ink-600">
          @noble/curves · @noble/post-quantum · vite · react · motion
        </span>
      </div>
    </footer>
  );
}

export default App;
