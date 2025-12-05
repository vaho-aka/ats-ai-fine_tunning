import { useState } from 'react';
import ScoreCard from './ScoreCard';
import type { ResumeJobPair } from './types';
import rawDataset from './data.json';
import { usePersistentPairs } from './usePersistentPairs';

const dataset = rawDataset as ResumeJobPair[];

export default function ScoringApp() {
  const { pairs, setPairs } = usePersistentPairs(dataset);
  const [index, setIndex] = useState<number>(0);

  const current = pairs[index];

  const updateScore = (newScore: number) => {
    const clone = [...pairs];
    clone[index] = { ...clone[index], score: newScore };
    setPairs(clone);
  };

  const saveJSON = () => {
    const blob = new Blob([JSON.stringify(pairs, null, 2)], {
      type: 'application/json',
    });

    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');

    a.href = url;
    a.download = 'scored_pairs.json';
    a.click();

    URL.revokeObjectURL(url);
  };

  return (
    <div className="p-10 max-w-6xl mx-auto space-y-10">
      <h1 className="text-4xl font-extrabold text-center text-gray-900">
        Annotation Scoring UI
      </h1>

      <ScoreCard pair={current} onScoreChange={updateScore} />

      {/* Navigation */}
      <div className="flex justify-between items-center mt-4">
        <button
          disabled={index === 0}
          onClick={() => setIndex((i) => i - 1)}
          className="px-5 py-2 rounded-lg bg-gray-200 text-gray-800 font-medium hover:bg-gray-300 disabled:opacity-50 transition"
        >
          ← Précédent
        </button>

        <div className="text-lg font-semibold text-gray-700">
          {index + 1} / {pairs.length}
        </div>

        <button
          disabled={index === pairs.length - 1}
          onClick={() => setIndex((i) => i + 1)}
          className="px-5 py-2 rounded-lg bg-gray-200 text-gray-800 font-medium hover:bg-gray-300 disabled:opacity-50 transition"
        >
          Suivant →
        </button>
      </div>

      {/* Save JSON */}
      <div className="text-center">
        <button
          onClick={saveJSON}
          className="px-6 py-3 bg-blue-600 shadow-md text-white rounded-xl font-semibold hover:bg-blue-700 transition"
        >
          Télécharger les résultats
        </button>
      </div>
    </div>
  );
}
