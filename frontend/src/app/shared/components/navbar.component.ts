import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive } from '@angular/router';
import { filter } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-navbar',
  standalone: true,
  imports: [RouterLink, RouterLinkActive],
  template: `
    @if (!authRoute()) {
      <header class="topbar">
        <a class="brand" routerLink="/dashboard" aria-label="EduQuiz home">
          <span class="brand-mark">✦</span><span>Edu<span class="brand-accent">Quiz</span></span>
        </a>
        @if (auth.isAuthenticated()) {
          <button class="menu-toggle" [attr.aria-expanded]="menuOpen()" aria-label="Toggle navigation" (click)="toggleMenu()">
            <span></span><span></span><span></span>
          </button>
          <nav class="main-nav" [class.mobile-open]="menuOpen()" aria-label="Main navigation" (click)="closeMenu()">
            @if (auth.isAdmin()) {
              <a routerLink="/admin" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">Overview</a>
              <a routerLink="/admin/subjects" routerLinkActive="active">Subjects</a>
              <a routerLink="/admin/questions" routerLinkActive="active">Questions</a>
              <a routerLink="/admin/students" routerLinkActive="active">Students</a>
            } @else {
              <a routerLink="/dashboard" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">Learn</a>
              <a routerLink="/student/history" routerLinkActive="active">My progress</a>
            }
          </nav>
          <div class="topbar-user">
            <div class="user-avatar">{{ auth.user()?.name?.slice(0, 1) }}</div>
            <span class="user-context"><span class="user-name">{{ auth.user()?.name }}</span><span class="user-class">{{ auth.isAdmin() ? 'Admin' : 'Class ' + auth.user()?.class_level }}</span></span>
            <button class="button button-quiet button-small" (click)="logout()">Sign out</button>
          </div>
        } @else {
          <a class="button button-primary button-small" routerLink="/login">Sign in</a>
        }
      </header>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NavbarComponent {
  readonly auth = inject(AuthService);
  readonly menuOpen = signal(false);
  readonly authRoute = signal(!this.auth.isAuthenticated());
  private readonly router = inject(Router);

  constructor() {
    const updateAuthRoute = () => this.authRoute.set(['/login', '/register'].includes(this.router.url.split('?')[0]));
    if (this.router.navigated) updateAuthRoute();
    this.router.events.pipe(filter((event) => event instanceof NavigationEnd)).subscribe(updateAuthRoute);
  }

  closeMenu(): void {
    this.menuOpen.set(false);
  }

  toggleMenu(): void {
    this.menuOpen.update((open) => !open);
  }

  logout(): void {
    this.closeMenu();
    this.auth.logout(false);
    void this.router.navigateByUrl('/login');
  }
}
