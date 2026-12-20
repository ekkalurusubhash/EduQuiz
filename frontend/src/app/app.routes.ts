import { Routes } from '@angular/router';
import { authGuard, adminGuard, guestGuard } from './core/guards/auth.guards';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
  { path: 'login', canActivate: [guestGuard], loadComponent: () => import('./features/auth/auth-page.component').then((m) => m.AuthPageComponent) },
  { path: 'register', canActivate: [guestGuard], loadComponent: () => import('./features/auth/auth-page.component').then((m) => m.AuthPageComponent) },
  { path: 'dashboard', canActivate: [authGuard], loadComponent: () => import('./features/student/dashboard.component').then((m) => m.DashboardComponent) },
  { path: 'student/setup', canActivate: [authGuard], loadComponent: () => import('./features/student/quiz-setup.component').then((m) => m.QuizSetupComponent) },
  { path: 'student/quiz', canActivate: [authGuard], loadComponent: () => import('./features/student/quiz-runner.component').then((m) => m.QuizRunnerComponent) },
  { path: 'student/result', canActivate: [authGuard], loadComponent: () => import('./features/student/quiz-result.component').then((m) => m.QuizResultComponent) },
  { path: 'student/history', canActivate: [authGuard], loadComponent: () => import('./features/student/quiz-history.component').then((m) => m.QuizHistoryComponent) },
  { path: 'admin', canActivate: [adminGuard], loadComponent: () => import('./features/admin/admin-dashboard.component').then((m) => m.AdminDashboardComponent) },
  { path: 'admin/subjects', canActivate: [adminGuard], loadComponent: () => import('./features/admin/manage-subjects.component').then((m) => m.ManageSubjectsComponent) },
  { path: 'admin/questions', canActivate: [adminGuard], loadComponent: () => import('./features/admin/manage-questions.component').then((m) => m.ManageQuestionsComponent) },
  { path: 'admin/students', canActivate: [adminGuard], loadComponent: () => import('./features/admin/manage-students.component').then((m) => m.ManageStudentsComponent) },
  { path: '**', redirectTo: 'dashboard' },
];
