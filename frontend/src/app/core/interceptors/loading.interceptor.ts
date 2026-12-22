import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { finalize } from 'rxjs';
import { ApiLoadingService } from '../services/api-loading.service';

const loadingMessage = (url: string): string => {
  if (url.includes('/student/quiz/start')) return 'Creating a fresh AI quiz… this can take a little while.';
  if (url.includes('/student/quiz/submit')) return 'Checking your answers…';
  if (url.includes('/auth/demo')) return 'Opening the demo account…';
  return 'Loading your learning space…';
};

export const loadingInterceptor: HttpInterceptorFn = (request, next) => {
  if (request.url.includes('/student/quiz/check-answer')) return next(request);
  const release = inject(ApiLoadingService).begin(loadingMessage(request.url));
  return next(request).pipe(finalize(release));
};
