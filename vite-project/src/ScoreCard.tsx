import { useEffect, useState } from 'react';
import type { ScoreCardProps } from './types';

export default function ScoreCard({ pair, onScoreChange }: ScoreCardProps) {
  const [scoreInput, setScoreInput] = useState<string>(
    pair.score !== null ? String(pair.score) : ''
  );

  useEffect(() => {
    setScoreInput(pair.score !== null ? String(pair.score) : '');
  }, [pair]);

  const handleChange = (value: string) => {
    setScoreInput(value);
    const numeric = Number(value);
    if (!isNaN(numeric) && numeric >= 0 && numeric <= 100) {
      onScoreChange(numeric);
    }
  };

  // 🔍 Strong typed matching helper
  const matches = (skill: string, list: string[]): boolean => {
    return list.some(
      (item) => item.toLowerCase().trim() === skill.toLowerCase().trim()
    );
  };

  return (
    <div className="p-6 bg-white rounded-2xl shadow-lg border border-gray-200 space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Résumé */}
        <div className="space-y-3">
          <h2 className="text-xl font-bold text-gray-800">Résumé (CV)</h2>

          <div className="space-y-2">
            <p className="text-sm text-gray-600 font-semibold">Texte du CV :</p>
            <p className="whitespace-pre-wrap text-gray-800">
              {pair.resume_text}
            </p>

            <p className="text-sm text-gray-600 font-semibold mt-2">
              Compétences :
            </p>
            <ul className="list-none space-y-1">
              {pair.competences.map((skill, i) => {
                const match = matches(skill, pair.competences_requises);
                return (
                  <li
                    key={i}
                    className={`px-2 py-1 rounded-lg list-none w-fit ${
                      match
                        ? 'bg-green-100 text-green-800 border border-green-300'
                        : 'bg-red-100 text-red-800 border border-red-300'
                    }`}
                  >
                    {skill}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>

        {/* Job Offer */}
        <div className="space-y-3">
          <h2 className="text-xl font-bold text-gray-800">Offre d'emploi</h2>

          <div className="space-y-2">
            <p className="text-sm text-gray-600 font-semibold">Description :</p>
            <p className="whitespace-pre-wrap text-gray-800">
              {pair.job_description}
            </p>

            <p className="text-sm text-gray-600 font-semibold mt-2">
              Compétences requises :
            </p>
            <ul className="list-none space-y-1">
              {pair.competences_requises.map((skill, i) => {
                const match = matches(skill, pair.competences);
                return (
                  <li
                    key={i}
                    className={`px-2 py-1 list-none rounded-lg w-fit ${
                      match
                        ? 'bg-green-100 text-green-800 border border-green-300'
                        : 'bg-red-100 text-red-800 border border-red-300'
                    }`}
                  >
                    {skill}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </div>

      {/* Score Input */}
      <div className="text-center pt-4 border-t">
        <label className="block text-lg font-semibold text-gray-800 mb-2">
          Score (0–100)
        </label>

        <input
          type="number"
          min={0}
          max={100}
          value={scoreInput}
          onChange={(e) => handleChange(e.target.value)}
          className="border focus:outline-0 rounded-lg px-4 py-2 w-36 text-center shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        />
      </div>
    </div>
  );
}
