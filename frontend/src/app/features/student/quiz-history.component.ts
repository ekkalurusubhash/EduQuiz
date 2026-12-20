import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Attempt, AttemptDetail } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';
import { AttemptReviewComponent } from '../../shared/components/attempt-review.component';

@Component({
  selector: 'app-quiz-history',
  imports: [DatePipe, RouterLink, LoadingSpinnerComponent, AttemptReviewComponent],
  template: `
    <section class="dashboard-wrap">
      <div class="welcome-row"><div><div class="eyebrow">YOUR JOURNEY</div><h1>Progress looks good on you.</h1><p class="muted">Every quiz is a step forward. Here’s what you’ve been learning.</p></div><a class="button button-primary" routerLink="/dashboard">Take a quiz →</a></div>
      @if (loading()) { <app-loading-spinner /> }
      @else {
        <div class="history-summary"><div class="history-big">{{ attempts().length }}</div><div><b>learning moments</b><span>Keep going at your own pace.</span></div></div>
        @if (attempts().length) {
          <div class="table-wrap"><table><thead><tr><th>Subject</th><th>Score</th><th>Percentage</th><th>Date completed</th><th></th></tr></thead><tbody>
            @for (attempt of attempts(); track attempt.id) {
              <tr><td><span class="table-subject">{{ attempt.subject }}</span></td><td>{{ attempt.score }} / {{ attempt.total }}</td><td><span class="score-chip" [class.score-good]="attempt.passed">{{ attempt.percentage }}%</span></td><td>{{ attempt.completed_at | date:'medium' }}</td><td><button class="button button-outline button-small" (click)="review(attempt)">{{ selectedId() === attempt.id ? 'Hide review' : 'Review answers' }}</button></td></tr>
            }
          </tbody></table></div>
          @if (selectedId()) {
            @if (detailLoading()) { <app-loading-spinner label="Loading your answer review…" /> }
            @else { <app-attempt-review [attempt]="selectedAttempt()" /> }
          }
        } @else { <div class="empty-state"><span>◷</span><h2>Your story starts here</h2><p>Complete your first quiz and your progress will show up here.</p><a class="button button-primary" routerLink="/dashboard">Explore subjects →</a></div> }
      }
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class QuizHistoryComponent {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  readonly attempts = signal<Attempt[]>([]);
  readonly selectedAttempt = signal<AttemptDetail | null>(null);
  readonly selectedId = signal<number | null>(null);
  readonly detailLoading = signal(false);
  readonly loading = signal(true);
  constructor() {
    this.api.history().subscribe({ next: (items) => { this.attempts.set(items); this.loading.set(false); }, error: () => { this.loading.set(false); this.toast.show('Could not load your quiz history.', 'error'); } });
  }
  review(attempt: Attempt): void {
    if (this.selectedId() === attempt.id) {
      this.selectedId.set(null);
      this.selectedAttempt.set(null);
      return;
    }
    this.selectedId.set(attempt.id);
    this.selectedAttempt.set(null);
    this.detailLoading.set(true);
    this.api.attemptDetail(attempt.id).subscribe({
      next: (detail) => { this.selectedAttempt.set(detail); this.detailLoading.set(false); },
      error: () => { this.detailLoading.set(false); this.toast.show('Could not load this quiz review.', 'error'); },
    });
  }
}
