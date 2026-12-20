import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { finalize } from 'rxjs';
import { ApiLoadingService } from '../services/api-loading.service';

const loadingMessage = (url: string): string => {
  if (url.includes('/student/quiz/start')) return 'Creating a fresh AI quiz… this can take a little while.';
  if (url.includes('/student/quiz/submit')) return 'Checking your answers…';
  return 'Loading your learning space…';
};

export const loadingInterceptor: HttpInterceptorFn = (request, next) => {
  const release = inject(ApiLoadingService).begin(loadingMessage(request.url));
  return next(request).pipe(finalize(release));
};
