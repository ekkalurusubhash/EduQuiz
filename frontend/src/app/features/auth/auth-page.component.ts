import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-auth-page',
  imports: [FormsModule],
  template: `
    <section class="auth-layout">
      <div class="auth-story">
        <div class="brand auth-story-brand"><span class="brand-mark">✦</span><span>Edu<span class="brand-accent">Quiz</span></span></div>
        <div class="auth-rocket" aria-hidden="true">🚀</div>
        <div class="eyebrow"><span class="eyebrow-dot"></span> A little progress, every day</div>
        <h1>Big ideas start<br>with <span class="text-gradient">bright minds.</span></h1>
        <p>Practice, explore, and celebrate what you know. Your next learning win is just around the corner.</p>
        <div class="story-points">
          <div><span class="story-icon">✦</span><span><b>Made for your grade</b><small>Thoughtful quizzes for Classes 1–10</small></span></div>
          <div><span class="story-icon">↗</span><span><b>Progress you can see</b><small>Every attempt helps you grow</small></span></div>
        </div>
        <div class="story-note"><span>“Learning is a journey, not a race.”</span><small>— Your EduQuiz team</small></div>
      </div>
      <div class="auth-card">
        <div class="mobile-brand"><span class="brand-mark">✦</span><span>Edu<span class="brand-accent">Quiz</span></span></div>
        <div class="mobile-rocket" aria-hidden="true">🚀</div>
        <h2>{{ registering() ? 'Ready to shine?' : 'Welcome back!' }}</h2>
        <p class="muted">{{ registering() ? 'Start your learning journey today.' : 'Pick up right where you left off.' }}</p>
        <div class="auth-tabs" role="tablist">
          <button [class.selected]="!registering() && !adminMode()" (click)="setMode('student-login')">Student login</button>
          <button [class.selected]="registering()" (click)="setMode('register')">Student register</button>
        </div>
        <button class="admin-login-link" type="button" (click)="setMode(adminMode() ? 'student-login' : 'admin-login')">
          {{ adminMode() ? '← Student login' : 'Administrator sign in' }}
        </button>
        @if (error()) { <div class="inline-error" role="alert">{{ error() }}</div> }
        <form (ngSubmit)="submit()" #authForm="ngForm">
          @if (registering()) {
            <label class="field-label">Your name
              <input class="field-input" name="name" [(ngModel)]="name" required minlength="2" placeholder="e.g. Aanya Sharma">
            </label>
          }
          <label class="field-label">Email address
            <input class="field-input" type="email" name="email" [(ngModel)]="email" required email placeholder="you@example.com">
          </label>
          <label class="field-label">Password
            <input class="field-input" type="password" name="password" [(ngModel)]="password" required minlength="8" placeholder="At least 8 characters">
          </label>
          @if (registering()) {
            <label class="field-label">Your class
              <select class="field-input" name="classLevel" [(ngModel)]="classLevel" required>
                @for (level of levels; track level) { <option [ngValue]="level">Class {{ level }}</option> }
              </select>
            </label>
          }
          <button class="button button-primary button-full auth-submit" type="submit" [disabled]="authForm.invalid || loading()">
            {{ loading() ? 'Please wait…' : (registering() ? 'Create my account' : 'Sign in') }}
            @if (!loading()) { <span aria-hidden="true">→</span> }
          </button>
        </form>
        @if (!registering() && !adminMode()) {
          <div class="demo-signin">
            <div class="auth-divider"><span>or</span></div>
            <button class="button button-demo button-full" type="button" [disabled]="loading()" (click)="demoLogin()">
              {{ loading() ? 'Opening demo…' : 'Try the demo ✦' }}
            </button>
            <p>Explore as a Class {{ demoClassLevel }} student. Demo quiz history is shared.</p>
          </div>
        }
        <p class="auth-footer">By continuing, you agree to learn with kindness and curiosity.</p>
      </div>
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AuthPageComponent {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly toast = inject(ToastService);
  readonly levels = Array.from({ length: 10 }, (_, index) => index + 1);
  readonly demoClassLevel = 5;
  readonly registering = signal(this.router.url.startsWith('/register'));
  readonly adminMode = signal(false);
  readonly loading = signal(false);
  readonly error = signal('');
  name = '';
  email = '';
  password = '';
  classLevel = 5;

  constructor() {
    if (this.route.snapshot.routeConfig?.path === 'register') this.registering.set(true);
  }

  setMode(mode: 'student-login' | 'register' | 'admin-login'): void {
    this.registering.set(mode === 'register');
    this.adminMode.set(mode === 'admin-login');
    this.error.set('');
    void this.router.navigateByUrl(mode === 'register' ? '/register' : '/login', { replaceUrl: true });
  }

  submit(): void {
    this.loading.set(true);
    this.error.set('');
    const request = this.registering()
      ? this.auth.register(this.name, this.email, this.password, this.classLevel)
      : this.auth.login(this.email, this.password);
    request.pipe(finalize(() => this.loading.set(false))).subscribe({
      next: (user) => {
        if (this.adminMode() && user.user.role !== 'admin') {
          this.auth.logout(false);
          this.error.set('This account does not have administrator access.');
          return;
        }
        this.toast.show(this.registering() ? 'Welcome to EduQuiz!' : `Welcome back, ${user.user.name.split(' ')[0]}!`, 'success');
        void this.router.navigateByUrl(user.user.role === 'admin' ? '/admin' : '/dashboard');
      },
      error: (error: { error?: { detail?: string } }) => this.error.set(error.error?.detail ?? 'We couldn’t sign you in. Please try again.'),
    });
  }

  demoLogin(): void {
    if (this.loading() || this.registering() || this.adminMode()) return;
    this.loading.set(true);
    this.error.set('');
    this.auth.demoLogin().pipe(finalize(() => this.loading.set(false))).subscribe({
      next: () => {
        this.toast.show('Welcome to the EduQuiz demo!', 'success');
        void this.router.navigateByUrl('/dashboard');
      },
      error: (error: { error?: { detail?: string } }) => {
        this.error.set(error.error?.detail ?? 'The demo is temporarily unavailable. Please try again later.');
      },
    });
  }
}
