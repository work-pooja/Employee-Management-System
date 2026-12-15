import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { AUTH_URL } from './auth-api';
import { AuthStore } from './auth-store';
import { API_BASE } from './employee-api';

/** Sends the bearer token to our own API only, and signs out when the server says 401. */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith(`${API_BASE}/`)) {
    return next(req);
  }

  const auth = inject(AuthStore);
  const router = inject(Router);
  const token = auth.token();
  const request = token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;

  return next(request).pipe(
    catchError((error: unknown) => {
      const isAuthCall = req.url.startsWith(`${AUTH_URL}/`);
      if (error instanceof HttpErrorResponse && error.status === 401 && !isAuthCall && token) {
        // Token expired or revoked: drop the session and ask the user to sign in again.
        auth.logout();
        void router.navigate(['/signin']);
      }
      return throwError(() => error);
    }),
  );
};
