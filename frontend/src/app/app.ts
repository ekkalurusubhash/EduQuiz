import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { NavbarComponent } from './shared/components/navbar.component';
import { ToastContainerComponent } from './shared/components/toast-container.component';
import { ApiLoadingService } from './core/services/api-loading.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, NavbarComponent, ToastContainerComponent],
  template: `
    <app-navbar />
    <main class="page-shell"><router-outlet /></main>
    <app-toast-container />
    @if (apiLoading.active()) {
      <div class="api-loading-backdrop">
        <div class="api-loading-card" role="status" aria-live="polite">
          <span class="api-loading-spinner" aria-hidden="true"></span>
          <span>{{ apiLoading.message() }}</span>
        </div>
      </div>
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App {
  readonly apiLoading = inject(ApiLoadingService);
}
