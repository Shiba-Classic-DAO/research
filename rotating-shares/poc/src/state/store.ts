import {
  generateWallet,
  refreshShares,
  signWithShares,
  verifySignature,
  generatePQWallet,
  signPQ,
  verifyPQ,
  type PQWallet,
  type SharedWallet,
  type SigningResult,
} from '../lib/crypto';

export type { SharedWallet, PQWallet } from '../lib/crypto';

export interface PQSigningRecord {
  message: string;
  signature: Uint8Array;
  valid: boolean;
  signedAt: number;
}

export interface CapturedShare {
  partyIndex: number;
  epoch: number;
  share: bigint;
  capturedAt: number;
}

export interface SigningRecord {
  message: string;
  result: SigningResult;
  valid: boolean;
  epoch: number;
  signedAt: number;
}

export type LogKind = 'genesis' | 'rotate' | 'capture' | 'sign' | 'verify' | 'attack' | 'reset' | 'pqGenesis' | 'pqSign' | 'pqVerify' | 'autoRotate';

export interface LogEntry {
  id: number;
  kind: LogKind;
  epoch: number;
  at: number;
  message: string;
  detail?: string;
}

export interface AppState {
  wallet: SharedWallet | null;
  epoch: number;
  parties: number;
  rotatingPartyIdx: number | null; // for animation
  justRotated: boolean;
  captured: CapturedShare[];
  lastSigning: SigningRecord | null;
  pqWallet: PQWallet | null;
  lastPQSigning: PQSigningRecord | null;
  autoRotateInterval: number | null;
  autoRotateCountdown: number;
  log: LogEntry[];
  nextLogId: number;
}

export type Action =
  | { type: 'init'; parties: number }
  | { type: 'rotate' }
  | { type: 'rotateAnimDone' }
  | { type: 'capture'; partyIndex: number }
  | { type: 'sign'; message: string }
  | { type: 'reset' }
  | { type: 'setAutoRotate'; seconds: number | null }
  | { type: 'tickAutoRotate' }
  | { type: 'initPQ' }
  | { type: 'signPQ'; message: string }
  | { type: 'resetPQ' };

export function initialState(parties = 4): AppState {
  return {
    wallet: null,
    epoch: 0,
    parties,
    rotatingPartyIdx: null,
    justRotated: false,
    captured: [],
    lastSigning: null,
    pqWallet: null,
    lastPQSigning: null,
    autoRotateInterval: null,
    autoRotateCountdown: 0,
    log: [],
    nextLogId: 1,
  };
}

function pushLog(state: AppState, kind: LogKind, message: string, detail?: string): AppState {
  const entry: LogEntry = {
    id: state.nextLogId,
    kind,
    epoch: state.epoch,
    at: Date.now(),
    message,
    detail,
  };
  return {
    ...state,
    log: [entry, ...state.log].slice(0, 50),
    nextLogId: state.nextLogId + 1,
  };
}

export function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case 'init': {
      const wallet = generateWallet(action.parties);
      const fresh: AppState = {
        ...initialState(action.parties),
        wallet,
        epoch: 0,
      };
      return pushLog(
        fresh,
        'genesis',
        `Wallet generated — ${action.parties} parties, additive shares over secp256k1`,
        wallet.address,
      );
    }

    case 'rotate': {
      if (!state.wallet) return state;
      const { shares } = refreshShares(state.wallet.shares);
      const next: AppState = {
        ...state,
        wallet: { ...state.wallet, shares },
        epoch: state.epoch + 1,
        justRotated: true,
      };
      return pushLog(
        next,
        'rotate',
        `Epoch ${next.epoch}: shares refreshed`,
        `Σ deltas ≡ 0 (mod n); public key unchanged`,
      );
    }

    case 'rotateAnimDone':
      return { ...state, justRotated: false };

    case 'capture': {
      if (!state.wallet) return state;
      const share = state.wallet.shares[action.partyIndex];
      const cap: CapturedShare = {
        partyIndex: action.partyIndex,
        epoch: state.epoch,
        share,
        capturedAt: Date.now(),
      };
      return pushLog(
        { ...state, captured: [...state.captured, cap] },
        'capture',
        `Adversary captured share of party ${action.partyIndex + 1} at epoch ${state.epoch}`,
        `share = 0x${share.toString(16).padStart(64, '0').slice(0, 16)}…`,
      );
    }

    case 'sign': {
      if (!state.wallet) return state;
      const msgBytes = new TextEncoder().encode(action.message);
      const result = signWithShares(state.wallet.shares, msgBytes);
      const valid = verifySignature(state.wallet.publicKey, msgBytes, result.signature);
      const record: SigningRecord = {
        message: action.message,
        result,
        valid,
        epoch: state.epoch,
        signedAt: Date.now(),
      };
      const withSig = pushLog(
        { ...state, lastSigning: record },
        'sign',
        `Signed "${action.message.slice(0, 28)}${action.message.length > 28 ? '…' : ''}" at epoch ${state.epoch}`,
      );
      return pushLog(
        withSig,
        'verify',
        valid ? 'Signature verified against the stable public key ✓' : 'Signature INVALID',
      );
    }

    case 'reset':
      return pushLog(initialState(state.parties), 'reset', 'State reset');

    case 'setAutoRotate': {
      return {
        ...state,
        autoRotateInterval: action.seconds,
        autoRotateCountdown: action.seconds ?? 0,
      };
    }

    case 'tickAutoRotate': {
      if (!state.wallet || state.autoRotateInterval == null) return state;
      const nextCountdown = state.autoRotateCountdown - 1;
      if (nextCountdown > 0) {
        return { ...state, autoRotateCountdown: nextCountdown };
      }
      // rotate
      const { shares } = refreshShares(state.wallet.shares);
      const nextState: AppState = {
        ...state,
        wallet: { ...state.wallet, shares },
        epoch: state.epoch + 1,
        justRotated: true,
        autoRotateCountdown: state.autoRotateInterval,
      };
      return pushLog(nextState, 'rotate', `Epoch ${nextState.epoch}: shares refreshed (auto)`, `Σ deltas ≡ 0 (mod n); public key unchanged`);
    }

    case 'initPQ': {
      const pq = generatePQWallet();
      return pushLog(
        { ...state, pqWallet: pq },
        'pqGenesis',
        'PQ wallet generated — ML-DSA-65 (CRYSTALS-Dilithium)',
        pq.publicKeyHash,
      );
    }

    case 'signPQ': {
      if (!state.pqWallet) return state;
      const msgBytes = new TextEncoder().encode(action.message);
      const sig = signPQ(state.pqWallet.secretKey, msgBytes);
      const valid = verifyPQ(state.pqWallet.publicKey, msgBytes, sig);
      const record: PQSigningRecord = {
        message: action.message,
        signature: sig,
        valid,
        signedAt: Date.now(),
      };
      const withSig = pushLog(
        { ...state, lastPQSigning: record },
        'pqSign',
        `PQ signed "${action.message.slice(0, 28)}${action.message.length > 28 ? '…' : ''}"`,
      );
      return pushLog(
        withSig,
        'pqVerify',
        valid ? 'PQ signature verified ✓' : 'PQ signature INVALID',
      );
    }

    case 'resetPQ':
      return pushLog({ ...state, pqWallet: null, lastPQSigning: null }, 'reset', 'PQ state reset');

    default:
      return state;
  }
}
