import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

@Component({
  selector: 'app-confirm-modal',
  template: `
    @if (open()) {
      <div class="modal-backdrop" role="presentation" (click)="cancel.emit()">
        <section class="modal-card" role="dialog" aria-modal="true" [attr.aria-label]="title()" (click)="$event.stopPropagation()">
          <h2>{{ title() }}</h2><p>{{ message() }}</p>
          <div class="modal-actions"><button class="button button-quiet" (click)="cancel.emit()">Cancel</button><button class="button button-danger" (click)="confirm.emit()">Confirm</button></div>
        </section>
      </div>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ConfirmModalComponent {
  readonly open = input(false);
  readonly title = input('Please confirm');
  readonly message = input('');
  readonly confirm = output<void>();
  readonly cancel = output<void>();
}
