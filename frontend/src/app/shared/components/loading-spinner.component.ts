import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'app-loading-spinner',
  template: `<div class="loading-state"><span class="spinner"></span><span>{{ label() }}</span></div>`,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LoadingSpinnerComponent {
  readonly label = input('Loading your classroom…');
}
