import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { AuthStore } from './auth-store';
import { authInterceptor } from './auth.interceptor';

const USER = { id: 1, name: 'Ada', email: 'ada@example.com', role: 'admin' as const };

describe('authInterceptor', () => {
  let http: HttpClient;
  let controller: HttpTestingController;
  let store: AuthStore;
  let router: Router;

  beforeEach(() => {
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
        provideRouter([]),
      ],
    });
    http = TestBed.inject(HttpClient);
    controller = TestBed.inject(HttpTestingController);
    store = TestBed.inject(AuthStore);
    router = TestBed.inject(Router);
  });

  afterEach(() => controller.verify());

  function signIn(): void {
    store.login({ email: USER.email, password: 'pw-pw-pw-pw' }).subscribe();
    controller.expectOne('/api/v1/auth/login').flush({ accessToken: 'tok-123', tokenType: 'bearer', expiresIn: 3600, user: USER });
  }

  it('adds the bearer token to our API calls', () => {
    signIn();
    http.get('/api/v1/employees').subscribe();
    expect(controller.expectOne('/api/v1/employees').request.headers.get('Authorization')).toBe('Bearer tok-123');
  });

  it('does not send the token to other origins', () => {
    signIn();
    http.get('https://example.com/data').subscribe();
    expect(controller.expectOne('https://example.com/data').request.headers.has('Authorization')).toBe(false);
  });

  it('sends no header when signed out', () => {
    http.get('/api/v1/employees').subscribe();
    expect(controller.expectOne('/api/v1/employees').request.headers.has('Authorization')).toBe(false);
  });

  it('signs out and redirects to /signin when the API answers 401', () => {
    signIn();
    const navigate = vi.spyOn(router, 'navigate').mockResolvedValue(true);

    http.get('/api/v1/employees').subscribe({ error: () => undefined });
    controller.expectOne('/api/v1/employees').flush({ title: 'Unauthorized' }, { status: 401, statusText: 'Unauthorized' });

    expect(store.isAuthenticated()).toBe(false);
    expect(navigate).toHaveBeenCalledWith(['/signin']);
  });

  it('keeps the session on 403 (signed in but not allowed)', () => {
    signIn();
    http.delete('/api/v1/employees/1').subscribe({ error: () => undefined });
    controller.expectOne('/api/v1/employees/1').flush({ title: 'Forbidden' }, { status: 403, statusText: 'Forbidden' });

    expect(store.isAuthenticated()).toBe(true);
  });

  it('does not treat a failed login (401) as an expired session', () => {
    const navigate = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    store.login({ email: USER.email, password: 'wrong-wrong' }).subscribe({ error: () => undefined });
    controller.expectOne('/api/v1/auth/login').flush({ detail: 'Invalid email or password.' }, { status: 401, statusText: 'Unauthorized' });

    expect(navigate).not.toHaveBeenCalled();
  });
});
