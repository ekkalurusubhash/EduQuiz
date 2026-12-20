import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { QuizService } from '../../core/services/quiz.service';

@Component({
  selector: 'app-quiz-result',
  imports: [RouterLink],
  template: `
    @if (result(); as quizResult) {
      <section class="result-wrap">
        @if (quizResult.passed) {
          <div class="result-confetti" aria-hidden="true">
            @for (piece of confettiPieces; track $index) { <span [class]="'confetti-piece confetti-' + ($index % 5)">{{ piece }}</span> }
          </div>
        }
        <div class="result-content-grid">
          <section class="result-summary">
            <div class="result-medal" aria-hidden="true">🏆</div>
            <div class="eyebrow">QUIZ COMPLETE · {{ quizResult.subject }}</div>
            <h1>{{ heading }}</h1><p class="muted">{{ quizResult.passed ? 'Look how much you know! Keep learning and building confidence.' : 'Keep practicing — every attempt is a step forward.' }}</p>
            <div class="result-score-card">
              <div class="score-ring" [class.ring-great]="quizResult.percentage >= 50" [style.background]="'conic-gradient(#22c55e 0 ' + quizResult.percentage + '%, #e6f4eb ' + quizResult.percentage + '% 100%)'"><div><strong>{{ quizResult.percentage }}<small>%</small></strong><span>{{ quizResult.score }} / {{ quizResult.total }} correct</span></div></div>
              <div class="result-numbers"><div><strong>{{ quizResult.score }}<small> / {{ quizResult.total }}</small></strong><span>answers correct</span></div><div><strong>{{ quizResult.passed ? 'Passed ✦' : 'Keep going' }}</strong><span>50% pass mark</span></div></div>
            </div>
            <a class="button button-primary button-full new-quiz-button" routerLink="/dashboard">↻ &nbsp; New Random Quiz</a>
            <p class="result-encouragement">Every answer helps you grow 🌱</p>
          </section>
          <section class="result-review">
            <div class="review-heading"><div><div class="eyebrow">LEARN FROM EVERY ANSWER</div><h2>Answer review</h2></div><span class="review-position">{{ reviewIndex() + 1 }} of {{ quizResult.questions.length }}</span></div>
            @if (quizResult.questions[reviewIndex()]; as question) {
              <article class="review-card" [class.review-correct]="question.is_correct">
                <div class="review-copy">
                  <span class="question-label">QUESTION {{ question.index + 1 }} · {{ question.topic }}</span>
                  <h3>{{ question.question_text }}</h3>
                  <div class="review-options">
                    @for (option of question.options; track $index; let optionIndex = $index) {
                      <div class="review-option" [class.review-option-correct]="option === question.correct_answer" [class.review-option-selected]="option === question.selected_answer">
                        <span class="answer-letter">{{ letters[optionIndex] }}</span><span>{{ option }}</span>
                        @if (option === question.correct_answer) { <span class="review-option-status">Correct</span> }
                        @else if (option === question.selected_answer) { <span class="review-option-status">Your answer</span> }
                      </div>
                    }
                  </div>
                  <div class="review-answer-lines">
                    <p>Your answer <b>{{ question.selected_answer || 'Not answered' }}</b></p>
                    <p>Correct answer <b>{{ question.correct_answer }}</b></p>
                  </div>
                  <div class="review-explanation"><b>💡 Why?</b><span>{{ question.explanation }}</span></div>
                </div>
              </article>
            }
            <div class="review-controls">
              <button class="button button-outline" (click)="moveReview(-1)" [disabled]="reviewIndex() === 0">← Previous</button>
              <a class="text-link" routerLink="/student/history">View all progress</a>
              <button class="button button-outline" (click)="moveReview(1)" [disabled]="reviewIndex() >= quizResult.questions.length - 1">Next question →</button>
            </div>
          </section>
        </div>
      </section>
    } @else {
      <section class="empty-state"><h2>No result to show yet</h2><p>Finish a quiz to see your score and review.</p><button class="button button-primary" (click)="goHome()">Back to subjects</button></section>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class QuizResultComponent {
  readonly result = inject(QuizService).result;
  readonly confettiPieces = ['✦', '●', '✿', '★', '◆', '✦', '●', '✿', '★', '◆', '✦', '●'];
  readonly reviewIndex = signal(0);
  readonly letters = ['A', 'B', 'C', 'D'];
  private readonly router = inject(Router);
  get heading(): string {
    const score = this.result()?.percentage ?? 0;
    return score >= 90 ? 'Brilliant work!' : score >= 70 ? 'You’re doing great!' : score >= 40 ? 'Look how far you’ve come.' : 'Every try makes you stronger.';
  }
  goHome(): void {
    void this.router.navigateByUrl('/dashboard');
  }
  moveReview(direction: -1 | 1): void {
    const total = this.result()?.questions.length ?? 0;
    this.reviewIndex.update((index) => Math.max(0, Math.min(total - 1, index + direction)));
  }
}
