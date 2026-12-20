import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-toast-container',
  standalone: true,
  template: `
    <div class="toast-stack" aria-live="polite">
      @for (toast of toasts.messages(); track toast.id) {
        <div class="toast" [class]="'toast toast-' + toast.kind">
          <span>{{ toast.text }}</span>
          <button aria-label="Dismiss notification" (click)="toasts.dismiss(toast.id)">×</button>
        </div>
      }
    </div>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ToastContainerComponent {
  readonly toasts = inject(ToastService);
}
