import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { AttemptDetail } from '../../core/models/api.models';

@Component({
  selector: 'app-attempt-review',
  standalone: true,
  template: `
    @if (attempt(); as detail) {
      <section class="attempt-review-panel">
        <div class="attempt-review-heading">
          <div>
            <div class="eyebrow">QUIZ REVIEW</div>
            <h2>{{ detail.subject }} · Class {{ detail.class_level }}</h2>
            @if (detail.student_name) { <p>{{ detail.student_name }}</p> }
          </div>
          <span class="status-pill" [class.status-inactive]="!detail.passed">{{ detail.passed ? 'Passed' : 'Not passed' }} · {{ detail.percentage }}%</span>
        </div>
        <div class="attempt-question-list">
          @for (question of detail.questions; track question.index) {
            <article class="attempt-question">
              <div class="attempt-question-meta"><span class="question-label">QUESTION {{ question.index + 1 }}</span><span class="topic-tag">{{ question.topic }}</span></div>
              <h3>{{ question.question_text }}</h3>
              <div class="attempt-options">
                @for (option of question.options; track $index; let optionIndex = $index) {
                  <div class="attempt-option" [class.attempt-option-correct]="option === question.correct_answer" [class.attempt-option-selected]="option === question.selected_answer">
                    <span class="answer-letter">{{ letters[optionIndex] }}</span><span>{{ option }}</span>
                    @if (option === question.correct_answer) { <span class="attempt-option-label">Correct</span> }
                    @if (option === question.selected_answer && option !== question.correct_answer) { <span class="attempt-option-label">Your answer</span> }
                  </div>
                }
              </div>
              <p class="attempt-explanation"><b>Explanation:</b> {{ question.explanation || 'No explanation provided.' }}</p>
            </article>
          } @empty {
            <p class="muted">This attempt does not have a saved question snapshot.</p>
          }
        </div>
      </section>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AttemptReviewComponent {
  readonly attempt = input<AttemptDetail | null>(null);
  readonly letters = ['A', 'B', 'C', 'D'];
}
