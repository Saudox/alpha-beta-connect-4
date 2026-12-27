import { provideHttpClient, withInterceptors, HttpInterceptorFn, HttpResponse } from '@angular/common/http';
import { inject, NgZone, provideZoneChangeDetection } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { Observable, Subscriber } from 'rxjs';
import { AppComponent } from './app/app';

// Only the static build replaces HTTP calls. Local development still uses Flask.
let zone: NgZone;
const engine = new Worker('worker.js');
const pending = new Map<number, Subscriber<HttpResponse<unknown>>>();
let nextId = 0;
let failed = false;

engine.onmessage = ({ data: { id, result, error } }) => zone.run(() => {
  const response = pending.get(id);
  if (!response) return;
  if (error) response.error({ error: { error } });
  else {
    response.next(new HttpResponse({ body: result }));
    response.complete();
  }
});

engine.onerror = () => {
  failed = true;
  for (const response of pending.values()) {
    zone.run(() => response.error({ error: { error: 'Could not load the AI. Please reload the page.' } }));
  }
};

const localEngine: HttpInterceptorFn = (request, next) => {
  if (!request.url.startsWith('/api/games')) return next(request);
  zone ??= inject(NgZone);
  return new Observable<HttpResponse<unknown>>(response => {
    if (failed) {
      response.error({ error: { error: 'Reload the page to reconnect to the AI.' } });
      return;
    }
    const id = nextId++;
    pending.set(id, response);
    engine.postMessage({id, path: request.url, body: request.body ?? {}});
    return () => pending.delete(id);
  });
};

bootstrapApplication(AppComponent, {
  providers: [provideHttpClient(withInterceptors([localEngine])), provideZoneChangeDetection()],
}).catch((error: unknown) => console.error(error));
