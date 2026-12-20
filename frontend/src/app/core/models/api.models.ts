export interface User {
  id: number;
  name: string;
  email: string;
  role: 'student' | 'admin';
  class_level: number | null;
  is_active: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Subject {
  id: number;
  class_level: number;
  name: string;
  description: string;
  question_count: number;
}

export interface QuizQuestion {
  id: number;
  prompt: string;
  options: string[];
  difficulty: string;
  topic: string;
}

export interface QuizSession {
  session_id: string;
  subject: string;
  questions: QuizQuestion[];
}

export interface QuizAnswerCheck {
  is_correct: boolean;
}

export interface QuizResult {
  id: number;
  subject: string;
  class_level: number;
  score: number;
  total: number;
  percentage: number;
  passed: boolean;
  completed_at: string;
  questions: AttemptQuestionSnapshot[];
  student_name: string | null;
}

export interface AttemptQuestionSnapshot {
  index: number;
  question_text: string;
  options: string[];
  selected_answer: string | null;
  correct_answer: string;
  topic: string;
  explanation: string;
  is_correct: boolean;
}

export interface Attempt {
  id: number;
  subject: string;
  class_level: number;
  score: number;
  total: number;
  percentage: number;
  passed: boolean;
  completed_at: string;
}

export interface AttemptDetail extends Attempt {
  questions: AttemptQuestionSnapshot[];
  student_name: string | null;
}

export interface DashboardStats {
  student_count: number;
  subject_count: number;
  question_count: number;
  attempt_count: number;
}

export interface AdminQuestion {
  id: number;
  subject_id: number;
  prompt: string;
  options: string[];
  correct_answer: string | null;
  explanation: string;
  difficulty: string;
}

export interface StudentSummary extends User {
  attempt_count: number;
}

export interface GeneratedQuestion {
  prompt: string;
  options: string[];
  correct_answer: string;
  explanation: string;
  difficulty: string;
}
