import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { SignUp } from './sign-up';

describe('SignUp', () => {
  let fixture: ComponentFixture<SignUp>;
  let el: HTMLElement;
  let http: HttpTestingController;
  let router: Router;

  const input = (id: string) => el.querySelector<HTMLInputElement>(`#${id}`)!;
  function type(id: string, value: string): void {
    input(id).value = value;
    input(id).dispatchEvent(new Event('input'));
  }
  function fill(overrides: Partial<Record<string, string>> = {}): void {
    const values = { name: 'Vera', email: 'vera@example.com', password: 'viewer-pass-1', confirmPassword: 'viewer-pass-1', ...overrides };
    Object.entries(values).forEach(([id, value]) => type(id, value!));
  }
  async function submit(): Promise<void> {
    el.querySelector('form')!.dispatchEvent(new Event('submit'));
    await fixture.whenStable();
  }

  beforeEach(async () => {
    sessionStorage.clear();
    await TestBed.configureTestingModule({
      imports: [SignUp],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();
    fixture = TestBed.createComponent(SignUp);
    el = fixture.nativeElement;
    http = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
    await fixture.whenStable();
  });

  afterEach(() => http.verify());

  it('renders the form with a link to sign in', () => {
    expect(el.querySelector('h3')?.textContent).toContain('Sign Up');
    expect(input('password').type).toBe('password');
    expect(input('confirmPassword').type).toBe('password');
    expect(el.querySelector('a[href="/signin"]')).not.toBeNull();
  });

  it('requires every field', async () => {
    await submit();
    fixture.detectChanges();
    expect(el.textContent).toContain('Name is required');
    expect(el.textContent).toContain('Email is required');
    expect(el.textContent).toContain('Password is required');
    http.expectNone('/api/v1/auth/register');
  });

  it('rejects a short password and a mismatched confirmation', async () => {
    fill({ password: 'short', confirmPassword: 'different' });
    await submit();
    fixture.detectChanges();
    expect(el.textContent).toContain('at least 8 characters');
    expect(el.textContent).toContain('Passwords do not match');
    http.expectNone('/api/v1/auth/register');
  });

  it('registers (without the confirmation field), signs in, and goes to /home', async () => {
    const navigate = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    fill();
    await submit();

    const register = http.expectOne('/api/v1/auth/register');
    expect(register.request.body).toEqual({ name: 'Vera', email: 'vera@example.com', password: 'viewer-pass-1' });
    register.flush({ id: 2, name: 'Vera', email: 'vera@example.com', role: 'viewer' }, { status: 201, statusText: 'Created' });

    http.expectOne('/api/v1/auth/login').flush({
      accessToken: 't', tokenType: 'bearer', expiresIn: 3600,
      user: { id: 2, name: 'Vera', email: 'vera@example.com', role: 'viewer' },
    });
    await fixture.whenStable();
    expect(navigate).toHaveBeenCalledWith(['/home']);
  });

  it('shows the server message when the email is already registered', async () => {
    fill();
    await submit();
    http.expectOne('/api/v1/auth/register').flush(
      { title: 'Conflict', status: 409, detail: 'An account with this email already exists.' },
      { status: 409, statusText: 'Conflict' },
    );
    fixture.detectChanges();
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('already exists');
  });
});
