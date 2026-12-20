import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Subject } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { ConfirmModalComponent } from '../../shared/components/confirm-modal.component';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';

@Component({
  selector: 'app-manage-subjects',
  imports: [FormsModule, ConfirmModalComponent, LoadingSpinnerComponent],
  template: `
    <section class="dashboard-wrap">
      <div class="welcome-row"><div><div class="eyebrow">CONTENT LIBRARY</div><h1>Subjects</h1><p class="muted">Make learning easy to navigate for every class.</p></div></div>
      <div class="admin-panel">
        @if (editing(); as subject) {
          <div class="panel-heading"><div><h2>Edit {{ subject.name }}</h2><p>Update the class, title, or description.</p></div><button class="button button-quiet button-small" (click)="editing.set(null)">Cancel</button></div>
          <form class="inline-form subject-form" (ngSubmit)="update()">
            <label class="field-label">Class<select class="field-input" name="editLevel" [(ngModel)]="editLevel">@for (i of levels; track i) { <option [ngValue]="i">Class {{ i }}</option> }</select></label>
            <label class="field-label">Subject name<input class="field-input" name="editName" [(ngModel)]="editName" required minlength="2"></label>
            <label class="field-label">Description<input class="field-input" name="editDescription" [(ngModel)]="editDescription"></label>
            <button class="button button-primary" type="submit" [disabled]="saving() || editName.trim().length < 2">{{ saving() ? 'Saving…' : 'Save changes' }}</button>
          </form>
        } @else {
        <div class="panel-heading"><div><h2>Add a subject</h2><p>Subjects are grouped by class level.</p></div></div>
        <form class="inline-form subject-form" (ngSubmit)="create()">
          <label class="field-label">Class<select class="field-input" name="level" [(ngModel)]="level">@for (i of levels; track i) { <option [ngValue]="i">Class {{ i }}</option> }</select></label>
          <label class="field-label">Subject name<input class="field-input" name="name" [(ngModel)]="name" required minlength="2" placeholder="e.g. Art & Design"></label>
          <label class="field-label">Description<input class="field-input" name="description" [(ngModel)]="description" placeholder="A short overview"></label>
          <button class="button button-primary" type="submit" [disabled]="saving() || name.trim().length < 2">{{ saving() ? 'Adding…' : 'Add subject +' }}</button>
        </form>
        }
      </div>
      <div class="section-heading"><div><div class="eyebrow">ALL LEARNING AREAS</div><h2>Subject directory <span class="count-pill">{{ subjects().length }}</span></h2></div></div>
      @if (loading()) { <app-loading-spinner /> } @else {
        <div class="table-wrap"><table><thead><tr><th>Class</th><th>Subject</th><th>Description</th><th>Questions</th><th></th></tr></thead><tbody>
          @for (subject of subjects(); track subject.id) {
            <tr><td><span class="class-tag">{{ subject.class_level }}</span></td><td><b>{{ subject.name }}</b></td><td>{{ subject.description || '—' }}</td><td>{{ subject.question_count }}</td><td><button class="button button-quiet button-small" (click)="beginEdit(subject)">Edit</button><button class="button button-quiet button-small danger-text" (click)="askDelete(subject)">Remove</button></td></tr>
          } @empty { <tr><td colspan="5" class="table-empty">No subjects have been added.</td></tr> }
        </tbody></table></div>
      }
      <app-confirm-modal [open]="!!deleting()" title="Remove this subject?" [message]="'“' + (deleting()?.name ?? '') + '” and its questions will be permanently removed.'" (cancel)="deleting.set(null)" (confirm)="remove()" />
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ManageSubjectsComponent {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  readonly subjects = signal<Subject[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly deleting = signal<Subject | null>(null);
  readonly editing = signal<Subject | null>(null);
  readonly levels = Array.from({ length: 10 }, (_, index) => index + 1);
  level = 1;
  name = '';
  description = '';
  editLevel = 1;
  editName = '';
  editDescription = '';
  constructor() { this.load(); }
  load(): void {
    this.api.adminSubjects().subscribe({ next: (items) => { this.subjects.set(items); this.loading.set(false); }, error: () => { this.loading.set(false); this.toast.show('Could not load subjects.', 'error'); } });
  }
  create(): void {
    this.saving.set(true);
    this.api.createSubject({ class_level: this.level, name: this.name.trim(), description: this.description.trim() }).subscribe({
      next: (subject) => { this.subjects.update((items) => [...items, subject].sort((a, b) => a.class_level - b.class_level || a.name.localeCompare(b.name))); this.name = ''; this.description = ''; this.saving.set(false); this.toast.show('Subject added.', 'success'); },
      error: (error: { error?: { detail?: string } }) => { this.saving.set(false); this.toast.show(error.error?.detail ?? 'Could not add subject.', 'error'); },
    });
  }
  askDelete(subject: Subject): void { this.deleting.set(subject); }
  beginEdit(subject: Subject): void {
    this.editing.set(subject);
    this.editLevel = subject.class_level;
    this.editName = subject.name;
    this.editDescription = subject.description;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  update(): void {
    const subject = this.editing();
    if (!subject) return;
    this.saving.set(true);
    this.api.updateSubject(subject.id, { class_level: this.editLevel, name: this.editName.trim(), description: this.editDescription.trim() }).subscribe({
      next: (updated) => { this.subjects.update((items) => items.map((item) => item.id === updated.id ? updated : item).sort((a, b) => a.class_level - b.class_level || a.name.localeCompare(b.name))); this.editing.set(null); this.saving.set(false); this.toast.show('Subject updated.', 'success'); },
      error: (error: { error?: { detail?: string } }) => { this.saving.set(false); this.toast.show(error.error?.detail ?? 'Could not update subject.', 'error'); },
    });
  }
  remove(): void {
    const subject = this.deleting();
    if (!subject) return;
    this.api.deleteSubject(subject.id).subscribe({
      next: () => { this.subjects.update((items) => items.filter((item) => item.id !== subject.id)); this.deleting.set(null); this.toast.show('Subject removed.', 'success'); },
      error: () => this.toast.show('Could not remove subject.', 'error'),
    });
  }
}
