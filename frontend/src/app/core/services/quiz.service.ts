import { Injectable, inject, signal } from '@angular/core';
import { tap } from 'rxjs';
import { ApiService } from './api.service';
import { QuizResult, QuizSession } from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class QuizService {
  private readonly api = inject(ApiService);
  readonly session = signal<QuizSession | null>(null);
  readonly result = signal<QuizResult | null>(null);
  readonly answers = signal<Record<number, number>>({});

  start(subjectId: number, count: number) {
    this.result.set(null);
    this.answers.set({});
    return this.api.startQuiz(subjectId, count).pipe(tap((session) => this.session.set(session)));
  }
  recordAnswer(questionId: number, optionIndex: number): void {
    this.answers.update((answers) => ({ ...answers, [questionId]: optionIndex }));
  }
  checkAnswer(sessionId: string, questionId: number, optionIndex: number) {
    return this.api.checkQuizAnswer(sessionId, questionId, optionIndex);
  }
  submit(sessionId: string, answers: Record<string, number>) {
    return this.api.submitQuiz(sessionId, answers);
  }
  setResult(result: QuizResult): void {
    this.result.set(result);
  }
}
