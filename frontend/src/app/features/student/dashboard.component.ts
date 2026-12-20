import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { Router } from '@angular/router';
import { finalize, forkJoin } from 'rxjs';
import { Attempt, Subject } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { AuthService } from '../../core/services/auth.service';
import { QuizService } from '../../core/services/quiz.service';
import { ToastService } from '../../core/services/toast.service';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';

@Component({
  selector: 'app-student-dashboard',
  imports: [DatePipe, LoadingSpinnerComponent],
  template: `
    @if (loading()) { <app-loading-spinner label="Preparing your classroom…" /> } @else {
      <section class="dashboard-wrap">
        <div class="dashboard-main">
          <div class="dashboard-content">
            <div class="welcome-row">
              <div><div class="eyebrow"><span class="eyebrow-dot"></span> YOUR LEARNING SPACE</div>
                <h1>Good morning, {{ firstName }}! <span class="wave">☀️</span></h1>
                <p class="muted">Ready to make today a little brighter?</p>
              </div>
              <div class="class-pill"><span>✿</span> Class {{ auth.user()?.class_level }}</div>
            </div>
            <div class="student-stats">
              <article class="mini-stat"><span class="stat-icon mint">✦</span><div><strong>{{ recentAttempts.length }}</strong><small>Quizzes completed</small></div></article>
              <article class="mini-stat"><span class="stat-icon lilac">★</span><div><strong>{{ averageScore }}%</strong><small>Average score</small></div></article>
              <article class="mini-stat"><span class="stat-icon peach">↗</span><div><strong>{{ subjects().length + funCategories().length }}</strong><small>Ways to learn</small></div></article>
            </div>
            <div class="section-heading"><div><div class="eyebrow">CHOOSE YOUR NEXT STEP</div><h2>Explore your subjects</h2></div></div>
            <div class="subject-grid">
              @for (subject of subjects(); track subject.id) {
                <button
                  type="button"
                  class="subject-card"
                  [class.subject-selected]="selectedSubject()?.id === subject.id"
                  [attr.aria-pressed]="selectedSubject()?.id === subject.id"
                  (click)="selectSubject(subject)"
                >
                  <div class="subject-card-top"><span class="subject-symbol" [attr.aria-label]="subject.name">{{ subjectIcon(subject.name) }}</span><span class="question-count">{{ subject.question_count }} questions</span></div>
                  <h3>{{ subject.name }}</h3><p>{{ subject.description }}</p>
                  <div class="subject-card-bottom"><span>Class {{ subject.class_level }}</span><span class="subject-choice">{{ selectedSubject()?.id === subject.id ? 'Selected ✓' : 'Choose →' }}</span></div>
                </button>
              } @empty {
                <div class="empty-state"><span>✦</span><h3>No subjects yet</h3><p>Your teacher is preparing your learning space.</p></div>
              }
            </div>
            <div class="section-heading fun-learning-heading"><div><div class="eyebrow">A LITTLE EXTRA FUN</div><h2>Kids Fun Learning</h2></div></div>
            <div class="subject-grid">
              @for (category of funCategories(); track category.id) {
                <button
                  type="button"
                  class="subject-card"
                  [class.subject-selected]="selectedFunCategory()?.id === category.id"
                  [attr.aria-pressed]="selectedFunCategory()?.id === category.id"
                  (click)="selectFunCategory(category)"
                >
                  <div class="subject-card-top"><span class="subject-symbol" [attr.aria-label]="category.name">{{ subjectIcon(category.name) }}</span><span class="question-count">AI-made every time</span></div>
                  <h3>{{ category.name }}</h3><p>{{ category.description }}</p>
                  <div class="subject-card-bottom"><span>Class {{ category.class_level }}</span><span class="subject-choice">{{ selectedFunCategory()?.id === category.id ? 'Selected ✓' : 'Choose →' }}</span></div>
                </button>
              } @empty {
                <div class="empty-state"><span>✦</span><h3>No fun categories yet</h3><p>Try again in a moment.</p></div>
              }
            </div>
          </div>
          <aside class="dashboard-setup">
            <div class="dashboard-setup-heading"><h2>Build your quiz</h2><span aria-hidden="true">✨</span></div>
            <p class="dashboard-setup-copy">A little practice goes a long way.</p>
            <div class="field-label">Selected learning area
              <div class="selected-subject-name">
                @if (selectedFunCategory(); as category) {
                  {{ subjectIcon(category.name) }} {{ category.name }} <span>· Class {{ category.class_level }}</span>
                } @else if (selectedSubject(); as subject) {
                  {{ subjectIcon(subject.name) }} {{ subject.name }} <span>· Class {{ subject.class_level }}</span>
                } @else {
                  Choose a subject or fun category
                }
              </div>
            </div>
            <div class="field-label question-count-label">Number of questions</div>
            <div class="question-count-options" role="group" aria-label="Number of quiz questions">
              @for (count of questionCounts; track count) {
                <button type="button" [class.selected]="questionCount() === count" [attr.aria-pressed]="questionCount() === count" (click)="questionCount.set(count)">{{ count }}</button>
              }
            </div>
            <button class="button button-primary button-full generate-quiz-button" (click)="startQuiz()" [disabled]="(!selectedSubject() && !selectedFunCategory()) || starting()">
              {{ starting() ? 'Making your quiz…' : selectedFunCategory() ? 'Start Fun Quiz' : 'Generate CBSE Quiz' }} @if (!starting()) { <span>✦</span> }
            </button>
            <div class="quiz-builder-note"><span>🪄</span><span>Fresh questions, just for you.<br>Ready when you are!</span></div>
          </aside>
        </div>
        @if (recentAttempts.length) {
          <section class="recent-section"><div class="section-heading"><div><div class="eyebrow">KEEP IT UP</div><h2>Recent quizzes</h2></div></div>
            <div class="table-wrap"><table><thead><tr><th>Subject</th><th>Score</th><th>When</th><th></th></tr></thead><tbody>
              @for (attempt of recentAttempts.slice(0, 3); track attempt.id) {
                <tr><td><span class="table-subject">{{ attempt.subject }}</span></td><td><span class="score-chip" [class.score-good]="attempt.percentage >= 70">{{ attempt.score }}/{{ attempt.total }} · {{ attempt.percentage }}%</span></td><td>{{ attempt.completed_at | date:'mediumDate' }}</td><td><span class="muted">Completed</span></td></tr>
              }
            </tbody></table></div>
          </section>
        }
      </section>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DashboardComponent {
  readonly auth = inject(AuthService);
  private readonly api = inject(ApiService);
  private readonly quiz = inject(QuizService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);
  readonly subjects = signal<Subject[]>([]);
  readonly funCategories = signal<Subject[]>([]);
  readonly selectedSubject = signal<Subject | null>(null);
  readonly selectedFunCategory = signal<Subject | null>(null);
  readonly loading = signal(true);
  readonly starting = signal(false);
  readonly questionCount = signal(10);
  readonly questionCounts = [10, 15, 20];
  recentAttempts: Attempt[] = [];
  readonly firstName = this.auth.user()?.name.split(' ')[0] ?? 'learner';
  get averageScore(): number {
    return this.recentAttempts.length ? Math.round(this.recentAttempts.reduce((sum, item) => sum + item.percentage, 0) / this.recentAttempts.length) : 0;
  }

  subjectIcon(subject: string): string {
    const key = subject.toLowerCase();
    if (key.includes('math')) return '🔢';
    if (key.includes('science') || key.includes('evs')) return '🔬';
    if (key.includes('english')) return '📚';
    if (key.includes('social')) return '🌍';
    if (key.includes('computer')) return '💻';
    if (key.includes('table')) return '✖️';
    if (key.includes('alphabet')) return '🔤';
    if (key.includes('fruit')) return '🍎';
    if (key.includes('flower')) return '🌼';
    return '✨';
  }

  constructor() {
    const user = this.auth.user();
    if (user?.role === 'admin') {
      void this.router.navigateByUrl('/admin');
      return;
    }
    const classLevel = user?.class_level ?? 5;
    forkJoin({
      subjects: this.api.subjects(classLevel),
      funCategories: this.api.funCategories(classLevel),
    }).subscribe({
      next: ({ subjects, funCategories }) => {
        this.subjects.set(subjects);
        this.funCategories.set(funCategories);
        this.selectedSubject.set(subjects[0] ?? null);
        this.loading.set(false);
      },
      error: () => { this.loading.set(false); this.toast.show('Could not load your subjects.', 'error'); },
    });
    this.api.history().subscribe({ next: (items) => this.recentAttempts = items, error: () => this.toast.show('Could not load your quiz history.', 'error') });
  }

  selectSubject(subject: Subject): void {
    this.selectedSubject.set(subject);
    this.selectedFunCategory.set(null);
  }

  selectFunCategory(category: Subject): void {
    this.selectedFunCategory.set(category);
    this.selectedSubject.set(null);
  }

  startQuiz(): void {
    const subject = this.selectedFunCategory() ?? this.selectedSubject();
    if (!subject || this.starting()) return;
    this.starting.set(true);
    this.quiz.start(subject.id, this.questionCount()).pipe(finalize(() => this.starting.set(false))).subscribe({
      next: (session) => void this.router.navigate(['/student/quiz'], { queryParams: { sessionId: session.session_id } }),
      error: (error: { error?: { detail?: string } }) => this.toast.show(error.error?.detail ?? 'Could not prepare your quiz.', 'error'),
    });
  }
}
