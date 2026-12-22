import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { AdminQuestion, Attempt, AttemptDetail, AuthResponse, DashboardStats, GeneratedQuestion, QuizAnswerCheck, QuizResult, QuizSession, StudentSummary, Subject, User } from '../models/api.models';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiUrl.replace(/\/+$/, '');

  login(email: string, password: string): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.base}/auth/login`, { email, password });
  }
  demoLogin(): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.base}/auth/demo`, {});
  }
  register(name: string, email: string, password: string, class_level: number): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.base}/auth/register`, { name, email, password, class_level });
  }
  me(): Observable<User> {
    return this.http.get<User>(`${this.base}/auth/me`);
  }
  subjects(classLevel: number): Observable<Subject[]> {
    return this.http.get<Subject[]>(`${this.base}/student/subjects`, { params: new HttpParams().set('class_level', classLevel) });
  }
  funCategories(classLevel: number): Observable<Subject[]> {
    return this.http.get<Subject[]>(`${this.base}/student/fun-categories`, { params: new HttpParams().set('class_level', classLevel) });
  }
  startQuiz(subjectId: number, questionCount: number): Observable<QuizSession> {
    return this.http.post<QuizSession>(`${this.base}/student/quiz/start`, { subject_id: subjectId, question_count: questionCount });
  }
  checkQuizAnswer(sessionId: string, questionId: number, selectedOptionIndex: number): Observable<QuizAnswerCheck> {
    return this.http.post<QuizAnswerCheck>(`${this.base}/student/quiz/check-answer`, {
      session_id: sessionId,
      question_id: questionId,
      selected_option_index: selectedOptionIndex,
    });
  }
  submitQuiz(sessionId: string, answers: Record<string, number>): Observable<QuizResult> {
    return this.http.post<QuizResult>(`${this.base}/student/quiz/submit`, { session_id: sessionId, answers });
  }
  history(): Observable<Attempt[]> {
    return this.http.get<Attempt[]>(`${this.base}/student/quiz/history`);
  }
  attemptDetail(attemptId: number): Observable<AttemptDetail> {
    return this.http.get<AttemptDetail>(`${this.base}/student/quiz/history/${attemptId}`);
  }
  stats(): Observable<DashboardStats> {
    return this.http.get<DashboardStats>(`${this.base}/admin/stats`);
  }
  adminSubjects(): Observable<Subject[]> {
    return this.http.get<Subject[]>(`${this.base}/admin/subjects`);
  }
  createSubject(payload: Pick<Subject, 'class_level' | 'name' | 'description'>): Observable<Subject> {
    return this.http.post<Subject>(`${this.base}/admin/subjects`, payload);
  }
  updateSubject(id: number, payload: Partial<Pick<Subject, 'class_level' | 'name' | 'description'>>): Observable<Subject> {
    return this.http.patch<Subject>(`${this.base}/admin/subjects/${id}`, payload);
  }
  deleteSubject(id: number): Observable<void> {
    return this.http.delete<void>(`${this.base}/admin/subjects/${id}`);
  }
  questions(): Observable<AdminQuestion[]> {
    return this.http.get<AdminQuestion[]>(`${this.base}/admin/questions`);
  }
  createQuestion(question: Omit<AdminQuestion, 'id'>): Observable<AdminQuestion> {
    return this.http.post<AdminQuestion>(`${this.base}/admin/questions`, question);
  }
  updateQuestion(id: number, question: Partial<Omit<AdminQuestion, 'id'>>): Observable<AdminQuestion> {
    return this.http.patch<AdminQuestion>(`${this.base}/admin/questions/${id}`, question);
  }
  deleteQuestion(id: number): Observable<void> {
    return this.http.delete<void>(`${this.base}/admin/questions/${id}`);
  }
  students(): Observable<StudentSummary[]> {
    return this.http.get<StudentSummary[]>(`${this.base}/admin/students`);
  }
  studentHistory(studentId: number): Observable<Attempt[]> {
    return this.http.get<Attempt[]>(`${this.base}/admin/students/${studentId}/history`);
  }
  studentAttemptDetail(studentId: number, attemptId: number): Observable<AttemptDetail> {
    return this.http.get<AttemptDetail>(`${this.base}/admin/students/${studentId}/history/${attemptId}`);
  }
  toggleStudent(id: number): Observable<User> {
    return this.http.patch<User>(`${this.base}/admin/students/${id}/status`, {});
  }
  generateQuestions(classLevel: number, subject: string, count: number): Observable<{ questions: GeneratedQuestion[]; preview_only: boolean }> {
    return this.http.post<{ questions: GeneratedQuestion[]; preview_only: boolean }>(`${this.base}/ai/generate-questions`, { class_level: classLevel, subject, count });
  }
}
