import type { CapturedShare, SharedWallet } from '../state/store';
import { attackerReconstruction, scalarToHex } from '../lib/crypto';

interface AttackTimelineProps {
  wallet: SharedWallet | null;
  captured: CapturedShare[];
  currentEpoch: number;
}

export function AttackTimeline({ wallet, captured, currentEpoch }: AttackTimelineProps) {
  if (!wallet || captured.length === 0) return null;

  const maxEpoch = Math.max(currentEpoch, ...captured.map((c) => c.epoch));
  const epochs = Array.from({ length: maxEpoch + 1 }, (_, i) => i);

  const cellW = 36;
  const cellH = 28;
  const padL = 80;
  const padT = 40;
  const width = padL + epochs.length * cellW + 24;
  const height = padT + wallet.parties * cellH + 24;

  return (
    <section className="relative overflow-hidden rounded-xl border border-accent-rust/30 bg-gradient-to-br from-ink-900 to-ink-950 p-5">
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="font-serif text-xl italic text-accent-rust">attack timeline</h2>
        <span className="font-mono text-[10px] uppercase tracking-[0.3em] text-ink-400">
          partial compromise simulation
        </span>
      </div>

      <div className="overflow-x-auto">
        <svg width={width} height={height} className="font-mono text-[10px]">
          {/* header row: epochs */}
          <text x={8} y={padT - 16} fill="#5e5e6b" className="text-[10px] uppercase tracking-widest">
            epoch
          </text>
          {epochs.map((e) => (
            <g key={e}>
              <rect
                x={padL + e * cellW}
                y={0}
                width={cellW}
                height={padT - 4}
                fill={e === currentEpoch ? 'rgba(124,224,224,0.08)' : 'transparent'}
              />
              <text
                x={padL + e * cellW + cellW / 2}
                y={padT - 12}
                textAnchor="middle"
                fill={e === currentEpoch ? '#7ce0e0' : '#5e5e6b'}
                className="text-[10px]"
              >
                {e}
              </text>
            </g>
          ))}

          {/* party rows */}
          {Array.from({ length: wallet.parties }, (_, p) => {
            const capturesAtEpoch = new Map<number, CapturedShare[]>();
            captured
              .filter((c) => c.partyIndex === p)
              .forEach((c) => {
                const arr = capturesAtEpoch.get(c.epoch) ?? [];
                arr.push(c);
                capturesAtEpoch.set(c.epoch, arr);
              });

            return (
              <g key={p}>
                <text x={8} y={padT + p * cellH + cellH / 2 + 4} fill="#8a8a94" className="text-[10px]">
                  party {p + 1}
                </text>
                {epochs.map((e) => {
                  const caps = capturesAtEpoch.get(e) ?? [];
                  const isCaptured = caps.length > 0;
                  const isStale = isCaptured && e < currentEpoch;
                  const isCurrent = e === currentEpoch;

                  return (
                    <g key={e}>
                      <rect
                        x={padL + e * cellW}
                        y={padT + p * cellH}
                        width={cellW}
                        height={cellH}
                        fill={
                          isStale
                            ? 'rgba(226,72,62,0.15)'
                            : isCaptured
                              ? 'rgba(226,72,62,0.35)'
                              : isCurrent
                                ? 'rgba(124,224,224,0.06)'
                                : 'rgba(255,255,255,0.02)'
                        }
                        stroke="rgba(42,42,51,0.6)"
                        strokeWidth={1}
                      />
                      {isCaptured && (
                        <>
                          <circle
                            cx={padL + e * cellW + cellW / 2}
                            cy={padT + p * cellH + cellH / 2}
                            r={isStale ? 3 : 5}
                            fill={isStale ? '#e2483e' : '#f5a524'}
                          />
                          {!isStale && (
                            <text
                              x={padL + e * cellW + cellW / 2}
                              y={padT + p * cellH + cellH / 2 + 1}
                              textAnchor="middle"
                              fill="#0d0d10"
                              className="text-[8px] font-bold"
                            >
                              !
                            </text>
                          )}
                        </>
                      )}
                    </g>
                  );
                })}
              </g>
            );
          })}

          {/* attacker reconstruction row */}
          <text x={8} y={padT + wallet.parties * cellH + 20} fill="#e2483e" className="text-[10px] uppercase tracking-widest">
            attacker
          </text>
          {epochs.map((e) => {
            const staleCaps = captured.filter((c) => c.epoch < e);
            if (staleCaps.length === 0) return null;
            // For each epoch, show whether using any stale share gives wrong address
            const realD = wallet.shares.reduce<bigint>((acc, s) => ((acc + s) % (2n ** 256n - 2n ** 32n - 977n) + (2n ** 256n - 2n ** 32n - 977n)) % (2n ** 256n - 2n ** 32n - 977n), 0n);
            // Simplified: show a red X if any stale share used at this epoch would fail
            const wouldFail = staleCaps.some((cap) => {
              try {
                const fake = attackerReconstruction(cap.share, cap.partyIndex, wallet.shares);
                return fake !== realD;
              } catch {
                return true;
              }
            });

            return (
              <g key={`atk-${e}`}>
                <rect
                  x={padL + e * cellW}
                  y={padT + wallet.parties * cellH + 8}
                  width={cellW}
                  height={cellH}
                  fill={wouldFail ? 'rgba(226,72,62,0.12)' : 'rgba(200,242,92,0.08)'}
                  stroke="rgba(42,42,51,0.4)"
                  strokeWidth={1}
                />
                <text
                  x={padL + e * cellW + cellW / 2}
                  y={padT + wallet.parties * cellH + 8 + cellH / 2 + 4}
                  textAnchor="middle"
                  fill={wouldFail ? '#e2483e' : '#c8f25c'}
                  className="text-[12px]"
                >
                  {wouldFail ? '✗' : '✓'}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      <div className="mt-3 flex flex-wrap gap-4 font-mono text-[10px] uppercase tracking-widest text-ink-400">
        <span className="flex items-center gap-1.5">
          <span className="block h-2.5 w-2.5 rounded-full bg-accent-amber" /> fresh capture
        </span>
        <span className="flex items-center gap-1.5">
          <span className="block h-2 w-2 rounded-full bg-accent-rust" /> stale
        </span>
        <span className="flex items-center gap-1.5">
          <span className="block h-2.5 w-2.5 rounded-full bg-accent-rust/20" /> reconstruction fails
        </span>
      </div>
    </section>
  );
}
