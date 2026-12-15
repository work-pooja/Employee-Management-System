import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, map, switchMap, tap } from 'rxjs';
import { AuthApi, AuthUser, LoginInput, RegisterInput } from './auth-api';

const STORAGE_KEY = 'ems.session';

interface Session {
  token: string;
  user: AuthUser;
}

/** Holds the signed-in user and access token. The token (never the password) is kept in
 * sessionStorage so a page refresh keeps you signed in; closing the tab signs you out. */
@Injectable({ providedIn: 'root' })
export class AuthStore {
  private readonly api = inject(AuthApi);
  private readonly session = signal<Session | null>(readSession());

  readonly user = computed(() => this.session()?.user ?? null);
  readonly token = computed(() => this.session()?.token ?? null);
  readonly isAuthenticated = computed(() => this.session() !== null);
  readonly isAdmin = computed(() => this.user()?.role === 'admin');

  login(input: LoginInput): Observable<AuthUser> {
    return this.api.login(input).pipe(
      tap((response) => this.setSession({ token: response.accessToken, user: response.user })),
      map((response) => response.user),
    );
  }

  /** Creates the account, then signs in with the same credentials. */
  signUp(input: RegisterInput): Observable<AuthUser> {
    return this.api
      .register(input)
      .pipe(switchMap(() => this.login({ email: input.email, password: input.password })));
  }

  logout(): void {
    this.session.set(null);
    writeSession(null);
  }

  private setSession(session: Session): void {
    this.session.set(session);
    writeSession(session);
  }
}

function readSession(): Session | null {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw) as Partial<Session>;
    return parsed.token && parsed.user ? (parsed as Session) : null;
  } catch {
    return null;
  }
}

function writeSession(session: Session | null): void {
  try {
    if (session) {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    } else {
      sessionStorage.removeItem(STORAGE_KEY);
    }
  } catch {
    // Storage can be blocked (private mode); the in-memory session still works.
  }
}
