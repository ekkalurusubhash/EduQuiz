import { ChangeDetectionStrategy, Component, OnDestroy, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';
import { QuizService } from '../../core/services/quiz.service';
import { ToastService } from '../../core/services/toast.service';
import { ProgressBarComponent } from '../../shared/components/progress-bar.component';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';

@Component({
  selector: 'app-quiz-runner',
  imports: [RouterLink, ProgressBarComponent, LoadingSpinnerComponent],
  template: `
    @if (loading()) { <app-loading-spinner label="Building your quiz…" /> }
    @else if (session(); as quiz) {
      <section class="quiz-layout">
        <div class="quiz-topline"><a class="back-link" routerLink="/dashboard">← Leave quiz</a><span class="timer-pill">◷ &nbsp; {{ timerLabel() }}</span></div>
        <div class="quiz-heading"><div><div class="eyebrow">{{ quiz.subject }} · YOUR QUIZ</div><h1>You're on a roll!</h1><p>One question at a time. You’ve got this.</p></div><div class="question-counter">Question <b>{{ currentIndex() + 1 }}</b> of {{ quiz.questions.length }}</div></div>
        <app-progress-bar [value]="progress()" />
        <nav class="question-palette" aria-label="Jump to question">
          @for (question of quiz.questions; track question.id; let i = $index) {
            <button
              class="question-pill"
              [class.question-pill-current]="currentIndex() === i"
              [class.question-pill-answered]="answers()[question.id] !== undefined"
              [attr.aria-current]="currentIndex() === i ? 'step' : null"
              [attr.aria-label]="'Question ' + (i + 1) + (answers()[question.id] !== undefined ? ', answered' : ', unanswered')"
              [disabled]="questionLocked() || checkingAnswer() || submitting()"
              (click)="goTo(i)"
            >{{ i + 1 }}</button>
          }
        </nav>
        @if (currentQuestion(); as question) {
          <article class="question-card" [class.question-enter]="questionTransition() === 'enter'" [class.question-exit]="questionTransition() === 'exit'">
            <div class="question-meta"><span class="topic-pill">✦ &nbsp; {{ question.topic || quiz.subject }}</span><span class="difficulty-tag">{{ question.difficulty }}</span></div>
            <h2>{{ question.prompt }}</h2>
            <div class="answer-list">
              @for (option of question.options; track $index; let idx = $index) {
                <button
                  class="answer-option"
                  [class.answer-selected]="answers()[question.id] === idx"
                  [class.answer-option-correct]="answerFeedback()[question.id] === true && answers()[question.id] === idx"
                  [class.answer-option-incorrect]="answerFeedback()[question.id] === false && answers()[question.id] === idx"
                  [class.answer-pop]="checkingAnswer() && answers()[question.id] === idx"
                  [attr.aria-pressed]="answers()[question.id] === idx"
                  [disabled]="checkingAnswer() || submitting() || answerFeedback()[question.id] !== undefined || (answers()[question.id] !== undefined && answers()[question.id] !== idx)"
                  (click)="choose(question.id, idx)"
                >
                  <span class="answer-letter">{{ letters[idx] }}</span><span>{{ option }}</span>@if (answers()[question.id] === idx) { <span class="answer-check">{{ answerFeedback()[question.id] === false ? '×' : '✓' }}</span> }
                </button>
              }
            </div>
            @if (checkingAnswer()) {
              <p class="answer-feedback" role="status" aria-live="polite">Checking your answer…</p>
            } @else if (answerFeedback()[question.id] === true) {
              <p class="answer-feedback answer-feedback-correct" role="status" aria-live="polite">Correct! Great job.</p>
            } @else if (answerFeedback()[question.id] === false) {
              <p class="answer-feedback answer-feedback-incorrect" role="status" aria-live="polite">Not quite. The correct answer and explanation will appear in your results.</p>
            }
            <div class="question-actions">
              <button class="button button-quiet quiz-control" (click)="previous()" [disabled]="currentIndex() === 0 || questionLocked() || checkingAnswer() || submitting()">← Previous</button>
              @if (currentIndex() < quiz.questions.length - 1) {
                <button class="button button-primary quiz-control" (click)="next()" [disabled]="questionLocked() || checkingAnswer() || submitting()">Next question <span>→</span></button>
              } @else {
                <button class="button button-primary quiz-control" (click)="submit()" [disabled]="submitting() || questionLocked() || checkingAnswer()">{{ submitting() ? 'Grading your answers…' : 'Submit quiz ✦' }}</button>
              }
            </div>
          </article>
        }
        <p class="quiz-footnote">No rush. Think it through, then choose your best answer.</p>
      </section>
    } @else {
      <section class="empty-state"><span>◌</span><h2>Quiz unavailable</h2><p>{{ error() || 'We could not load this quiz.' }}</p><button class="button button-primary" (click)="goHome()">Back to subjects</button></section>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class QuizRunnerComponent implements OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly quizService = inject(QuizService);
  private readonly toast = inject(ToastService);
  readonly session = this.quizService.session;
  readonly loading = signal(true);
  readonly submitting = signal(false);
  readonly checkingAnswer = signal(false);
  readonly questionLocked = signal(false);
  readonly answerFeedback = signal<Record<number, boolean>>({});
  readonly questionTransition = signal<'enter' | 'exit' | 'idle'>('enter');
  readonly error = signal('');
  readonly currentIndex = signal(0);
  readonly elapsedSeconds = signal(0);
  readonly timerLabel = computed(() => {
    const minutes = Math.floor(this.elapsedSeconds() / 60).toString().padStart(2, '0');
    const seconds = (this.elapsedSeconds() % 60).toString().padStart(2, '0');
    return `${minutes}:${seconds}`;
  });
  readonly answers = this.quizService.answers;
  readonly letters = ['A', 'B', 'C', 'D', 'E', 'F'];
  readonly currentQuestion = computed(() => this.session()?.questions[this.currentIndex()] ?? null);
  readonly progress = computed(() => {
    const total = this.session()?.questions.length ?? 1;
    return Math.round(((this.currentIndex() + 1) / total) * 100);
  });

  constructor() {
    this.reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const sessionId = this.route.snapshot.queryParamMap.get('sessionId');
    if (sessionId && this.session()?.session_id === sessionId) {
      this.loading.set(false);
      this.timerId = window.setInterval(() => this.elapsedSeconds.update((seconds) => seconds + 1), 1000);
      return;
    }
    this.error.set('This quiz session has expired or is no longer available. Start a new quiz.');
    this.loading.set(false);
  }

  ngOnDestroy(): void {
    if (this.timerId !== undefined) window.clearInterval(this.timerId);
  }

  private readonly reducedMotion: boolean;
  private timerId: number | undefined;

  choose(id: number, optionIndex: number): void {
    if (this.questionLocked() || this.checkingAnswer() || this.submitting() || this.answerFeedback()[id] !== undefined) return;
    const previousAnswer = this.answers()[id];
    if (previousAnswer !== undefined && previousAnswer !== optionIndex) return;
    const sessionId = this.session()?.session_id;
    if (!sessionId) {
      this.toast.show('This quiz session has expired. Start a new quiz.', 'error');
      return;
    }

    this.quizService.recordAnswer(id, optionIndex);
    this.checkingAnswer.set(true);
    this.quizService.checkAnswer(sessionId, id, optionIndex).subscribe({
      next: (result) => {
        this.answerFeedback.update((feedback) => ({ ...feedback, [id]: result.is_correct }));
        this.checkingAnswer.set(false);
      },
      error: (error: { error?: { detail?: string } }) => {
        this.checkingAnswer.set(false);
        this.toast.show(error.error?.detail ?? 'Could not check your answer. Select it again to retry.', 'error');
      },
    });
  }
  next(): void {
    const total = this.session()?.questions.length ?? 0;
    if (this.currentIndex() < total - 1) this.moveTo(this.currentIndex() + 1);
  }
  previous(): void {
    if (this.currentIndex() > 0) this.moveTo(this.currentIndex() - 1);
  }
  goTo(index: number): void {
    const total = this.session()?.questions.length ?? 0;
    if (index >= 0 && index < total && index !== this.currentIndex()) this.moveTo(index);
  }
  private moveTo(index: number): void {
    if (this.questionLocked() || this.checkingAnswer() || this.submitting()) return;
    this.questionLocked.set(true);
    if (this.reducedMotion) {
      this.currentIndex.set(index);
      this.questionTransition.set('idle');
      this.questionLocked.set(false);
      return;
    }
    this.questionTransition.set('exit');
    window.setTimeout(() => {
      this.currentIndex.set(index);
      this.questionTransition.set('enter');
      this.questionLocked.set(false);
      window.setTimeout(() => this.questionTransition.set('idle'), 320);
    }, 300);
  }
  submit(): void {
    const session = this.session();
    if (!session || this.submitting() || this.questionLocked() || this.checkingAnswer()) return;
    this.questionLocked.set(true);
    if (!this.reducedMotion) {
      this.questionTransition.set('exit');
      window.setTimeout(() => this.submitNow(session.session_id), 300);
      return;
    }
    this.submitNow(session.session_id);
  }
  private submitNow(sessionId: string): void {
    this.submitting.set(true);
    const answers: Record<string, number> = {};
    for (const [id, answer] of Object.entries(this.answers())) answers[id] = answer;
    this.quizService.submit(sessionId, answers).pipe(finalize(() => { this.submitting.set(false); this.questionLocked.set(false); })).subscribe({
      next: (result) => {
        this.quizService.setResult(result);
        void this.router.navigateByUrl('/student/result');
      },
      error: (error: { error?: { detail?: string } }) => this.toast.show(error.error?.detail ?? 'Could not submit your quiz. Please try again.', 'error'),
    });
  }
  goHome(): void {
    void this.router.navigateByUrl('/dashboard');
  }
}
