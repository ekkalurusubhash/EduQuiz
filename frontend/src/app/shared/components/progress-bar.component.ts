import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'app-progress-bar',
  template: `
    <div class="progress-track" role="progressbar" [attr.aria-valuenow]="value()" aria-valuemin="0" aria-valuemax="100" aria-label="Quiz progress">
      <span class="progress-fill" [style.width.%]="value()"></span>
      <span class="progress-star" [style.left.%]="value()">⭐</span>
    </div>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ProgressBarComponent {
  readonly value = input(0);
}
