import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';
import { AuthResponse, User } from '../models/api.models';
import { ApiService } from './api.service';

const TOKEN_KEY = 'edu-quiz-token';
const USER_KEY = 'edu-quiz-user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  readonly token = signal<string | null>(localStorage.getItem(TOKEN_KEY));
  readonly user = signal<User | null>(this.readUser());
  readonly isAuthenticated = computed(() => !!this.token() && !!this.user());
  readonly isAdmin = computed(() => this.user()?.role === 'admin');

  login(email: string, password: string) {
    return this.api.login(email, password).pipe(tap((response) => this.save(response)));
  }
  demoLogin() {
    return this.api.demoLogin().pipe(tap((response) => this.save(response)));
  }
  register(name: string, email: string, password: string, classLevel: number) {
    return this.api.register(name, email, password, classLevel).pipe(tap((response) => this.save(response)));
  }
  logout(redirect = true): void {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    this.token.set(null);
    this.user.set(null);
    if (redirect) void this.router.navigateByUrl('/login');
  }
  private save(response: AuthResponse): void {
    localStorage.setItem(TOKEN_KEY, response.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(response.user));
    this.token.set(response.access_token);
    this.user.set(response.user);
  }
  private readUser(): User | null {
    try {
      const saved = localStorage.getItem(USER_KEY);
      return saved ? JSON.parse(saved) as User : null;
    } catch {
      localStorage.removeItem(USER_KEY);
      return null;
    }
  }
}
