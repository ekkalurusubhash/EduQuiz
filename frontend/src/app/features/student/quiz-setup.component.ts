import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { finalize } from 'rxjs';
import { Subject } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { AuthService } from '../../core/services/auth.service';
import { QuizService } from '../../core/services/quiz.service';
import { ToastService } from '../../core/services/toast.service';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';

@Component({
  selector: 'app-quiz-setup',
  imports: [RouterLink, LoadingSpinnerComponent],
  template: `
    @if (loading()) { <app-loading-spinner label="Getting your quiz ready…" /> }
    @else if (subject(); as selectedSubject) {
      <section class="setup-layout">
        <a class="back-link" routerLink="/dashboard">← Back to subjects</a>
        <div class="setup-card">
          <div class="setup-symbol">✦</div>
          <div class="eyebrow">A LITTLE PREPARATION</div>
          <h1>Ready for {{ selectedSubject.name }}?</h1>
          <p>Fresh multiple-choice questions, made for your class and this subject. Take them at your own pace.</p>
          <div class="setup-choices" role="group" aria-label="Quiz question count">
            @for (count of questionCounts; track count) {
              <button type="button" class="setup-choice" [class.setup-choice-selected]="questionCount() === count" [attr.aria-pressed]="questionCount() === count" (click)="questionCount.set(count)">
                <strong>{{ count }}</strong><span>questions</span>@if (questionCount() === count) { <span class="choice-check">✓</span> }
              </button>
            }
          </div>
          <div class="setup-note"><span>✿</span> Your quiz has at least 10 questions. Your answers are graded when you submit.</div>
          <button class="button button-primary button-full setup-start" (click)="start()" [disabled]="starting()">
            {{ starting() ? 'Preparing your quiz…' : 'Let’s begin' }} @if (!starting()) { <span>→</span> }
          </button>
        </div>
      </section>
    } @else {
      <section class="empty-state"><span>◌</span><h2>Subject not found</h2><p>{{ error() || 'Choose a subject from your dashboard to set up a quiz.' }}</p><a class="button button-primary" routerLink="/dashboard">Back to subjects</a></section>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class QuizSetupComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);
  private readonly quiz = inject(QuizService);
  private readonly toast = inject(ToastService);
  readonly subject = signal<Subject | null>(null);
  readonly loading = signal(true);
  readonly starting = signal(false);
  readonly error = signal('');
  readonly questionCount = signal(10);
  readonly questionCounts = [10, 15, 20];

  constructor() {
    const subjectId = Number(this.route.snapshot.queryParamMap.get('subjectId'));
    const classLevel = this.auth.user()?.class_level;
    if (!subjectId || !classLevel) {
      this.error.set('Select a subject from your class dashboard.');
      this.loading.set(false);
      return;
    }
    this.api.subjects(classLevel).subscribe({
      next: (items) => {
        this.subject.set(items.find((item) => item.id === subjectId) ?? null);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('We could not load this subject.');
        this.loading.set(false);
      },
    });
  }

  start(): void {
    const subject = this.subject();
    if (!subject || this.starting()) return;
    this.starting.set(true);
    this.quiz.start(subject.id, this.questionCount()).pipe(finalize(() => this.starting.set(false))).subscribe({
      next: (session) => void this.router.navigate(['/student/quiz'], { queryParams: { sessionId: session.session_id } }),
      error: (error: { error?: { detail?: string } }) => this.toast.show(error.error?.detail ?? 'Could not prepare this quiz.', 'error'),
    });
  }
}
