export interface ResumeJobPair {
  id: number;
  resume_text: string;
  competences: string[];
  job_description: string;
  competences_requises: string[];
  score: number | null;
  type: 'match' | 'neutral' | 'opposite';
}

export interface ScoreCardProps {
  pair: ResumeJobPair;
  onScoreChange: (score: number) => void;
}

export interface Resume {
  resume_experience: string;
  competences: string[];
  pdf_name: string;
}

export interface Job_offer {
  description: string;
  competences_requises: string[];
  type: 'match' | 'neutral' | 'opposite';
  title: string;
}

export interface Job_offers {
  pdf_name: string;
  offers: Job_offer[];
}

export interface ScoreCardProps {
  pair: ResumeJobPair;
  onScoreChange: (score: number) => void;
}
