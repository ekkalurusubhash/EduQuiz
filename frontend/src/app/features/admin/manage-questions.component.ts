import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AdminQuestion, GeneratedQuestion, Subject } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { AiQuestionService } from '../../core/services/ai-question.service';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';

@Component({
  selector: 'app-manage-questions',
  imports: [FormsModule, LoadingSpinnerComponent],
  template: `
    <section class="dashboard-wrap">
      <div class="welcome-row"><div><div class="eyebrow">CONTENT LIBRARY</div><h1>Quiz questions</h1><p class="muted">Write questions yourself or use AI for a first-draft preview.</p></div><button class="button button-outline" (click)="aiOpen.set(!aiOpen())">✦ Generate with AI</button></div>
      @if (aiOpen()) {
        <div class="ai-panel">
          <div class="panel-heading"><div><span class="ai-chip">✦ AI QUESTION STUDIO</span><h2>Generate a fresh set</h2><p>Review every question before adding it. Nothing is saved automatically.</p></div><button class="icon-button" aria-label="Close AI generator" (click)="aiOpen.set(false)">×</button></div>
          <div class="inline-form ai-form">
            <label class="field-label">Class<select class="field-input" name="aiLevel" [(ngModel)]="aiLevel">@for (i of levels; track i) { <option [ngValue]="i">Class {{ i }}</option> }</select></label>
            <label class="field-label">Subject<input class="field-input" name="aiSubject" [(ngModel)]="aiSubject" placeholder="e.g. Mathematics"></label>
            <label class="field-label">Questions<select class="field-input" name="aiCount" [(ngModel)]="aiCount">@for (i of [3,5,8,10]; track i) { <option [ngValue]="i">{{ i }} questions</option> }</select></label>
            <button class="button button-primary" (click)="generate()" [disabled]="generating() || aiSubject.trim().length < 2">{{ generating() ? 'Thinking…' : 'Generate preview ✦' }}</button>
          </div>
          @if (generated().length) {
            <div class="generated-list">
              @for (question of generated(); track $index; let i = $index) {
                <article class="generated-item"><span class="question-label">DRAFT {{ i + 1 }} · {{ question.difficulty }}</span><h3>{{ question.prompt }}</h3><p class="muted">{{ question.options.join(' · ') }}</p><p class="correct-answer">Correct: {{ question.correct_answer }}</p></article>
              }
              <button class="button button-primary" (click)="addGenerated()" [disabled]="savingGenerated()">{{ savingGenerated() ? 'Adding questions…' : 'Add all to selected class subject' }}</button>
            </div>
          }
        </div>
      }
      <div class="admin-panel">
        <div class="panel-heading"><div><h2>Add a question</h2><p>Create a multiple-choice question for an existing subject.</p></div></div>
        <form class="question-form" (ngSubmit)="create()">
          <label class="field-label">Subject<select class="field-input" name="subject" [(ngModel)]="subjectId" required><option [ngValue]="0" disabled>Select a subject</option>@for (subject of subjects(); track subject.id) { <option [ngValue]="subject.id">Class {{ subject.class_level }} · {{ subject.name }}</option> }</select></label>
          <label class="field-label">Question<input class="field-input" name="prompt" [(ngModel)]="prompt" required placeholder="Write your question…"></label>
          <div class="option-form-grid">
            @for (i of [0,1,2,3]; track i) { <label class="field-label">Option {{ letters[i] }}<input class="field-input" [name]="'option' + i" [(ngModel)]="options[i]" required></label> }
          </div>
          <div class="inline-form"><label class="field-label">Correct answer<select class="field-input" name="correct" [(ngModel)]="correctIndex">@for (i of [0,1,2,3]; track i) { <option [ngValue]="i">Option {{ letters[i] }}</option> }</select></label>
            <label class="field-label">Difficulty<select class="field-input" name="difficulty" [(ngModel)]="difficulty"><option>easy</option><option>medium</option><option>hard</option></select></label>
            <label class="field-label">Explanation (optional)<input class="field-input" name="explanation" [(ngModel)]="explanation"></label>
            <button class="button button-primary" type="submit" [disabled]="saving() || !subjectId || !prompt.trim() || incompleteOptions">Add question +</button>
          </div>
        </form>
      </div>
      <div class="section-heading"><div><div class="eyebrow">QUESTION BANK</div><h2>All questions <span class="count-pill">{{ questions().length }}</span></h2></div><select class="field-input filter-select" name="filter" [(ngModel)]="filterSubject"><option [ngValue]="0">All subjects</option>@for (subject of subjects(); track subject.id) { <option [ngValue]="subject.id">Class {{ subject.class_level }} · {{ subject.name }}</option> }</select></div>
      @if (loading()) { <app-loading-spinner /> } @else {
        <div class="question-bank">
          @for (question of filteredQuestions(); track question.id; let i = $index) {
            <article class="bank-question">
              <div class="bank-question-title"><span class="question-label">Q{{ i + 1 }}</span><h3>{{ question.prompt }}</h3><button class="button button-quiet button-small" (click)="beginEdit(question)">{{ editingQuestionId() === question.id ? 'Cancel' : 'Edit' }}</button><button class="button button-quiet button-small danger-text" (click)="remove(question)">Delete</button></div>
              @if (editingQuestionId() === question.id) {
                <form class="question-edit-form" (ngSubmit)="saveEdit(question)">
                  <label class="field-label">Question<input class="field-input" name="editPrompt" [(ngModel)]="editPrompt" required></label>
                  <label class="field-label">Options (separate with commas)<input class="field-input" name="editOptions" [(ngModel)]="editOptionsText" required></label>
                  <div class="inline-form"><label class="field-label">Correct answer<input class="field-input" name="editAnswer" [(ngModel)]="editAnswer" required></label>
                    <label class="field-label">Explanation<input class="field-input" name="editExplanation" [(ngModel)]="editExplanation"></label>
                    <label class="field-label">Difficulty<select class="field-input" name="editDifficulty" [(ngModel)]="editDifficulty"><option>easy</option><option>medium</option><option>hard</option></select></label>
                    <button class="button button-primary" type="submit" [disabled]="savingEdit() || !editIsValid">{{ savingEdit() ? 'Saving…' : 'Save changes' }}</button>
                  </div>
                </form>
              } @else {
                <div class="bank-options">@for (option of question.options; track option) { <span [class.bank-correct]="option === question.correct_answer">{{ option }}</span> }</div>
              }
            </article>
          } @empty { <div class="empty-state"><p>No questions match this filter.</p></div> }
        </div>
      }
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ManageQuestionsComponent {
  private readonly api = inject(ApiService);
  private readonly ai = inject(AiQuestionService);
  private readonly toast = inject(ToastService);
  readonly subjects = signal<Subject[]>([]);
  readonly questions = signal<AdminQuestion[]>([]);
  readonly generated = signal<GeneratedQuestion[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly generating = signal(false);
  readonly savingGenerated = signal(false);
  readonly savingEdit = signal(false);
  readonly aiOpen = signal(false);
  readonly editingQuestionId = signal<number | null>(null);
  readonly levels = Array.from({ length: 10 }, (_, index) => index + 1);
  readonly letters = ['A', 'B', 'C', 'D'];
  readonly filteredQuestions = () => this.questions().filter((question) => !this.filterSubject || question.subject_id === this.filterSubject);
  get incompleteOptions(): boolean {
    return this.options.some((option) => !option.trim());
  }
  subjectId = 0;
  prompt = '';
  options = ['', '', '', ''];
  correctIndex = 0;
  difficulty = 'medium';
  explanation = '';
  filterSubject = 0;
  aiLevel = 5;
  aiSubject = 'Mathematics';
  aiCount = 5;
  editPrompt = '';
  editOptionsText = '';
  editAnswer = '';
  editExplanation = '';
  editDifficulty = 'medium';
  get editIsValid(): boolean {
    const options = this.editOptionsText.split(',').map((option) => option.trim()).filter(Boolean);
    return this.editPrompt.trim().length >= 5 && options.length >= 2 && options.length <= 6 && options.includes(this.editAnswer.trim());
  }

  constructor() {
    this.load();
  }
  load(): void {
    this.api.adminSubjects().subscribe({ next: (items) => { this.subjects.set(items); if (!this.subjectId && items.length) this.subjectId = items[0].id; }, error: () => this.toast.show('Could not load subjects.', 'error') });
    this.api.questions().subscribe({ next: (items) => { this.questions.set(items); this.loading.set(false); }, error: () => { this.loading.set(false); this.toast.show('Could not load questions.', 'error'); } });
  }
  create(): void {
    const options = this.options.map((option) => option.trim());
    this.saving.set(true);
    this.api.createQuestion({ subject_id: this.subjectId, prompt: this.prompt.trim(), options, correct_answer: options[this.correctIndex], explanation: this.explanation.trim(), difficulty: this.difficulty }).subscribe({
      next: (question) => { this.questions.update((items) => [question, ...items]); this.prompt = ''; this.options = ['', '', '', '']; this.explanation = ''; this.saving.set(false); this.toast.show('Question added to the bank.', 'success'); },
      error: (error: { error?: { detail?: string } }) => { this.saving.set(false); this.toast.show(error.error?.detail ?? 'Could not add question.', 'error'); },
    });
  }
  remove(question: AdminQuestion): void {
    this.api.deleteQuestion(question.id).subscribe({ next: () => { this.questions.update((items) => items.filter((item) => item.id !== question.id)); this.toast.show('Question removed.', 'success'); }, error: () => this.toast.show('Could not remove question.', 'error') });
  }
  beginEdit(question: AdminQuestion): void {
    if (this.editingQuestionId() === question.id) {
      this.editingQuestionId.set(null);
      return;
    }
    this.editingQuestionId.set(question.id);
    this.editPrompt = question.prompt;
    this.editOptionsText = question.options.join(', ');
    this.editAnswer = question.correct_answer ?? '';
    this.editExplanation = question.explanation;
    this.editDifficulty = question.difficulty;
  }
  saveEdit(question: AdminQuestion): void {
    if (!this.editIsValid) return;
    const options = this.editOptionsText.split(',').map((option) => option.trim()).filter(Boolean);
    this.savingEdit.set(true);
    this.api.updateQuestion(question.id, { prompt: this.editPrompt.trim(), options, correct_answer: this.editAnswer.trim(), explanation: this.editExplanation.trim(), difficulty: this.editDifficulty }).subscribe({
      next: (updated) => { this.questions.update((items) => items.map((item) => item.id === updated.id ? updated : item)); this.editingQuestionId.set(null); this.savingEdit.set(false); this.toast.show('Question updated.', 'success'); },
      error: (error: { error?: { detail?: string } }) => { this.savingEdit.set(false); this.toast.show(error.error?.detail ?? 'Could not update question.', 'error'); },
    });
  }
  generate(): void {
    this.generating.set(true);
    this.generated.set([]);
    this.ai.generate(this.aiLevel, this.aiSubject.trim(), this.aiCount).subscribe({
      next: (result) => { this.generated.set(result.questions); this.generating.set(false); this.toast.show('Preview ready. Review before adding.', 'success'); },
      error: (error: { error?: { detail?: string } }) => { this.generating.set(false); this.toast.show(error.error?.detail ?? 'AI generation failed.', 'error'); },
    });
  }
  addGenerated(): void {
    const subject = this.subjects().find((item) => item.id === this.subjectId);
    if (!subject || subject.class_level !== this.aiLevel || subject.name.toLowerCase() !== this.aiSubject.trim().toLowerCase()) {
      this.toast.show('Choose a subject matching the generated class and subject first.', 'error');
      return;
    }
    const drafts = this.generated();
    if (!drafts.length) return;
    this.savingGenerated.set(true);
    let remaining = drafts.length;
    const failedDrafts: GeneratedQuestion[] = [];
    for (const draft of drafts) {
      this.api.createQuestion({ subject_id: subject.id, prompt: draft.prompt, options: draft.options, correct_answer: draft.correct_answer, explanation: draft.explanation, difficulty: draft.difficulty }).subscribe({
        next: (question) => { this.questions.update((items) => [question, ...items]); if (--remaining === 0) this.finishGenerated(failedDrafts); },
        error: () => { failedDrafts.push(draft); if (--remaining === 0) this.finishGenerated(failedDrafts); },
      });
    }
  }
  private finishGenerated(failedDrafts: GeneratedQuestion[]): void {
    this.savingGenerated.set(false);
    this.generated.set(failedDrafts);
    this.toast.show(failedDrafts.length ? 'Some questions could not be saved. The remaining drafts are still available to retry.' : 'Generated questions added.', failedDrafts.length ? 'error' : 'success');
  }
}
