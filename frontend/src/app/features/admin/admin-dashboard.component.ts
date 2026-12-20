import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DashboardStats } from '../../core/models/api.models';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { LoadingSpinnerComponent } from '../../shared/components/loading-spinner.component';

@Component({
  selector: 'app-admin-dashboard',
  imports: [RouterLink, LoadingSpinnerComponent],
  template: `
    @if (loading()) { <app-loading-spinner label="Loading your dashboard…" /> } @else {
      <section class="dashboard-wrap">
        <div class="welcome-row"><div><div class="eyebrow"><span class="eyebrow-dot"></span> ADMINISTRATION</div><h1>Your classroom, at a glance.</h1><p class="muted">Manage learning content and keep an eye on how students are doing.</p></div><div class="admin-badge">✦ Administrator</div></div>
        <div class="admin-stat-grid">
          <article class="admin-stat stat-blue"><span>♙</span><strong>{{ stats()?.student_count ?? 0 }}</strong><small>Active students</small></article>
          <article class="admin-stat stat-lavender"><span>▤</span><strong>{{ stats()?.subject_count ?? 0 }}</strong><small>Class subjects</small></article>
          <article class="admin-stat stat-amber"><span>✎</span><strong>{{ stats()?.question_count ?? 0 }}</strong><small>Quiz questions</small></article>
          <article class="admin-stat stat-green"><span>◷</span><strong>{{ stats()?.attempt_count ?? 0 }}</strong><small>Completed quizzes</small></article>
        </div>
        <div class="section-heading"><div><div class="eyebrow">QUICK ACTIONS</div><h2>Keep things moving</h2></div></div>
        <div class="admin-action-grid">
          <a class="admin-action-card" routerLink="/admin/subjects"><span class="action-icon mint">▤</span><h3>Manage subjects</h3><p>Organize subjects by class and update descriptions.</p><span class="action-arrow">Open subjects →</span></a>
          <a class="admin-action-card" routerLink="/admin/questions"><span class="action-icon lavender">✎</span><h3>Manage questions</h3><p>Add questions by hand or preview AI-generated ideas.</p><span class="action-arrow">Open questions →</span></a>
          <a class="admin-action-card" routerLink="/admin/students"><span class="action-icon peach">♙</span><h3>Manage students</h3><p>Review student accounts and their quiz activity.</p><span class="action-arrow">Open students →</span></a>
        </div>
      </section>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AdminDashboardComponent {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  readonly stats = signal<DashboardStats | null>(null);
  readonly loading = signal(true);
  constructor() {
    this.api.stats().subscribe({ next: (stats) => { this.stats.set(stats); this.loading.set(false); }, error: () => { this.loading.set(false); this.toast.show('Could not load dashboard statistics.', 'error'); } });
  }
}
