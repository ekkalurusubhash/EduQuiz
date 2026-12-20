import { Injectable, inject } from '@angular/core';
import { ApiService } from './api.service';

@Injectable({ providedIn: 'root' })
export class AiQuestionService {
  private readonly api = inject(ApiService);
  generate(classLevel: number, subject: string, count: number) {
    return this.api.generateQuestions(classLevel, subject, count);
  }
}
