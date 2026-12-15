import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { AuthStore } from './auth-store';

const ADMIN = { id: 1, name: 'Ada', email: 'ada@example.com', role: 'admin' as const };
const TOKEN_RESPONSE = { accessToken: 'tok-123', tokenType: 'bearer', expiresIn: 3600, user: ADMIN };

describe('AuthStore', () => {
  let http: HttpTestingController;

  function setup(): AuthStore {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    return TestBed.inject(AuthStore);
  }

  beforeEach(() => sessionStorage.clear());
  afterEach(() => http.verify());

  it('starts signed out', () => {
    const store = setup();
    expect(store.isAuthenticated()).toBe(false);
    expect(store.token()).toBeNull();
    expect(store.isAdmin()).toBe(false);
  });

  it('logs in against the versioned endpoint and keeps the token and user', () => {
    const store = setup();
    store.login({ email: 'ada@example.com', password: 'pw-pw-pw-pw' }).subscribe();

    const req = http.expectOne('/api/v1/auth/login');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ email: 'ada@example.com', password: 'pw-pw-pw-pw' });
    req.flush(TOKEN_RESPONSE);

    expect(store.isAuthenticated()).toBe(true);
    expect(store.token()).toBe('tok-123');
    expect(store.user()).toEqual(ADMIN);
    expect(store.isAdmin()).toBe(true);
  });

  it('never stores the password', () => {
    const store = setup();
    store.login({ email: 'ada@example.com', password: 'super-secret-pw' }).subscribe();
    http.expectOne('/api/v1/auth/login').flush(TOKEN_RESPONSE);

    expect(JSON.stringify(sessionStorage)).not.toContain('super-secret-pw');
  });

  it('restores the session after a page refresh', () => {
    setup().login({ email: 'ada@example.com', password: 'pw-pw-pw-pw' }).subscribe();
    http.expectOne('/api/v1/auth/login').flush(TOKEN_RESPONSE);

    TestBed.resetTestingModule();
    const reloaded = setup();
    expect(reloaded.token()).toBe('tok-123');
    expect(reloaded.user()?.email).toBe('ada@example.com');
  });

  it('treats a corrupt stored session as signed out', () => {
    sessionStorage.setItem('ems.session', '{not json');
    expect(setup().isAuthenticated()).toBe(false);
  });

  it('signUp registers, then signs in with the same credentials', () => {
    const store = setup();
    store.signUp({ name: 'Vera', email: 'vera@example.com', password: 'viewer-pass-1' }).subscribe();

    const register = http.expectOne('/api/v1/auth/register');
    expect(register.request.body.name).toBe('Vera');
    register.flush({ id: 2, name: 'Vera', email: 'vera@example.com', role: 'viewer' }, { status: 201, statusText: 'Created' });

    const login = http.expectOne('/api/v1/auth/login');
    expect(login.request.body).toEqual({ email: 'vera@example.com', password: 'viewer-pass-1' });
    login.flush({ ...TOKEN_RESPONSE, user: { id: 2, name: 'Vera', email: 'vera@example.com', role: 'viewer' } });

    expect(store.isAdmin()).toBe(false);
    expect(store.user()?.role).toBe('viewer');
  });

  it('logout clears the session and storage', () => {
    const store = setup();
    store.login({ email: 'ada@example.com', password: 'pw-pw-pw-pw' }).subscribe();
    http.expectOne('/api/v1/auth/login').flush(TOKEN_RESPONSE);

    store.logout();
    expect(store.isAuthenticated()).toBe(false);
    expect(sessionStorage.getItem('ems.session')).toBeNull();
  });
});
