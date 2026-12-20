import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { Attempt, AttemptDetail, StudentSummary } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';
import { AttemptReviewComponent } from '../../shared/components/attempt-review.component';

@Component({
  selector: 'app-manage-students',
  imports: [DatePipe, LoadingSpinnerComponent, AttemptReviewComponent],
  template: `
    <section class="dashboard-wrap">
      <div class="welcome-row"><div><div class="eyebrow">YOUR LEARNERS</div><h1>Student accounts</h1><p class="muted">View class placement and manage account access.</p></div><div class="admin-badge">♙ {{ students().length }} students</div></div>
      @if (loading()) { <app-loading-spinner /> } @else {
        <div class="table-wrap"><table><thead><tr><th>Student</th><th>Class</th><th>Quiz attempts</th><th>Status</th><th></th></tr></thead><tbody>
          @for (student of students(); track student.id) {
            <tr><td><div class="student-cell"><span class="user-avatar">{{ student.name.slice(0, 1) }}</span><span><b>{{ student.name }}</b><small>{{ student.email }}</small></span></div></td><td><span class="class-tag">Class {{ student.class_level }}</span></td><td>{{ student.attempt_count }}</td><td><span class="status-pill" [class.status-inactive]="!student.is_active">{{ student.is_active ? 'Active' : 'Paused' }}</span></td><td><button class="button button-outline button-small" (click)="viewHistory(student)">{{ expandedStudentId() === student.id ? 'Hide history' : 'View history' }}</button> <button class="button button-quiet button-small" (click)="toggle(student)">{{ student.is_active ? 'Pause account' : 'Reactivate' }}</button></td></tr>
          } @empty { <tr><td colspan="5" class="table-empty">No student accounts found.</td></tr> }
        </tbody></table></div>
      }
      @if (selectedStudent(); as student) {
        <section class="admin-panel student-history-panel">
          <div class="panel-heading"><div><div class="eyebrow">STUDENT HISTORY</div><h2>{{ student.name }}’s quiz attempts</h2><p>Open any completed attempt to inspect answers and explanations.</p></div></div>
          @if (historyLoading()) { <app-loading-spinner label="Loading student history…" /> }
          @else {
            @for (attempt of studentAttempts(); track attempt.id) {
              <article class="student-attempt-row">
                <div><b>{{ attempt.subject }}</b><small>Class {{ attempt.class_level }} · {{ attempt.completed_at | date:'medium' }}</small></div>
                <span class="score-chip" [class.score-good]="attempt.passed">{{ attempt.score }}/{{ attempt.total }} · {{ attempt.percentage }}% · {{ attempt.passed ? 'Passed' : 'Not passed' }}</span>
                <button class="button button-outline button-small" (click)="reviewAttempt(student.id, attempt)">{{ selectedAttemptId() === attempt.id ? 'Hide review' : 'View answers' }}</button>
              </article>
            } @empty {
              <div class="empty-state"><p>This student has no completed quizzes yet.</p></div>
            }
          }
          @if (selectedAttemptId()) {
            @if (detailLoading()) { <app-loading-spinner label="Loading attempt details…" /> }
            @else { <app-attempt-review [attempt]="selectedAttempt()" /> }
          }
        </section>
      }
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ManageStudentsComponent {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  readonly students = signal<StudentSummary[]>([]);
  readonly loading = signal(true);
  readonly selectedStudent = signal<StudentSummary | null>(null);
  readonly expandedStudentId = signal<number | null>(null);
  readonly studentAttempts = signal<Attempt[]>([]);
  readonly selectedAttempt = signal<AttemptDetail | null>(null);
  readonly selectedAttemptId = signal<number | null>(null);
  readonly historyLoading = signal(false);
  readonly detailLoading = signal(false);
  constructor() {
    this.api.students().subscribe({ next: (items) => { this.students.set(items); this.loading.set(false); }, error: () => { this.loading.set(false); this.toast.show('Could not load student accounts.', 'error'); } });
  }
  toggle(student: StudentSummary): void {
    this.api.toggleStudent(student.id).subscribe({
      next: (updated) => { this.students.update((items) => items.map((item) => item.id === updated.id ? { ...item, is_active: updated.is_active } : item)); this.toast.show(`Account ${updated.is_active ? 'reactivated' : 'paused'}.`, 'success'); },
      error: () => this.toast.show('Could not update the student account.', 'error'),
    });
  }
  viewHistory(student: StudentSummary): void {
    if (this.expandedStudentId() === student.id) {
      this.expandedStudentId.set(null);
      this.selectedStudent.set(null);
      this.selectedAttempt.set(null);
      this.selectedAttemptId.set(null);
      return;
    }
    this.expandedStudentId.set(student.id);
    this.selectedStudent.set(student);
    this.studentAttempts.set([]);
    this.selectedAttempt.set(null);
    this.selectedAttemptId.set(null);
    this.historyLoading.set(true);
    this.api.studentHistory(student.id).subscribe({
      next: (attempts) => { this.studentAttempts.set(attempts); this.historyLoading.set(false); },
      error: () => { this.historyLoading.set(false); this.toast.show('Could not load student history.', 'error'); },
    });
  }
  reviewAttempt(studentId: number, attempt: Attempt): void {
    if (this.selectedAttemptId() === attempt.id) {
      this.selectedAttemptId.set(null);
      this.selectedAttempt.set(null);
      return;
    }
    this.selectedAttemptId.set(attempt.id);
    this.selectedAttempt.set(null);
    this.detailLoading.set(true);
    this.api.studentAttemptDetail(studentId, attempt.id).subscribe({
      next: (detail) => { this.selectedAttempt.set(detail); this.detailLoading.set(false); },
      error: () => { this.detailLoading.set(false); this.toast.show('Could not load this quiz review.', 'error'); },
    });
  }
}
