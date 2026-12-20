import { Injectable, signal } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class ApiLoadingService {
  readonly active = signal(false);
  readonly message = signal('Loading your learning space…');

  private readonly requests = new Map<number, string>();
  private nextRequestId = 0;
  private showTimer: number | undefined;

  begin(message: string): () => void {
    const requestId = ++this.nextRequestId;
    this.requests.set(requestId, message);

    if (this.requests.size === 1) {
      this.showTimer = window.setTimeout(() => {
        if (this.requests.size > 0) {
          this.message.set(this.currentMessage());
          this.active.set(true);
        }
      }, 180);
    } else if (this.active()) {
      this.message.set(this.currentMessage());
    }

    let finished = false;
    return () => {
      if (finished) return;
      finished = true;
      this.requests.delete(requestId);

      if (this.requests.size === 0) {
        if (this.showTimer !== undefined) window.clearTimeout(this.showTimer);
        this.showTimer = undefined;
        this.active.set(false);
        this.message.set('Loading your learning space…');
      } else if (this.active()) {
        this.message.set(this.currentMessage());
      }
    };
  }

  private currentMessage(): string {
    const messages = [...this.requests.values()];
    return messages.find((message) => message !== 'Loading your learning space…') ?? messages[0];
  }
}
