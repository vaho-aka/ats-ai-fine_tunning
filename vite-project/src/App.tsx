import { Routes, Route } from 'react-router-dom';
import ScoringApp from './ScoringApp';
import './App.css';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<ScoringApp />} />
    </Routes>
  );
}
