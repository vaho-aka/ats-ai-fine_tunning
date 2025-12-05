import { useEffect, useState } from 'react';
import type { ResumeJobPair } from './types';

interface StoredState {
  version: number;
  pairs: ResumeJobPair[];
  index: number;
  savedAt: string;
}

const STORAGE_KEY = 'scoring_state_v1';
const DATASET_VERSION = 1;

// 🟢 1. Lazy loader (NO setState inside effects)
function loadInitialState(initialData: ResumeJobPair[]) {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return {
      pairs: initialData,
      index: 0,
    };
  }

  try {
    const parsed: StoredState = JSON.parse(raw);

    if (parsed.version !== DATASET_VERSION) {
      return {
        pairs: initialData,
        index: 0,
      };
    }

    return {
      pairs: parsed.pairs,
      index: parsed.index,
    };
  } catch {
    console.warn('❌ LocalStorage corrupted — resetting.');
    return {
      pairs: initialData,
      index: 0,
    };
  }
}

export function usePersistentPairs(initialData: ResumeJobPair[]) {
  // 🟢 2. Initialize from storage WITHOUT effect
  const [state, setState] = useState(() => loadInitialState(initialData));

  const { pairs, index } = state;

  // 🟢 3. Save to localStorage ONLY when state changes (OK)
  useEffect(() => {
    const payload: StoredState = {
      version: DATASET_VERSION,
      pairs,
      index,
      savedAt: new Date().toISOString(),
    };

    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  }, [pairs, index]);

  // 🟢 4. Safe setters
  const setPairs = (newPairs: ResumeJobPair[]) => {
    setState((prev) => ({ ...prev, pairs: newPairs }));
  };

  const setIndex = (newIndex: number) => {
    setState((prev) => ({ ...prev, index: newIndex }));
  };

  return {
    pairs,
    setPairs,
    index,
    setIndex,
  };
}
