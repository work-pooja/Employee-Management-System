import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { SignIn } from './sign-in';

describe('SignIn', () => {
  let fixture: ComponentFixture<SignIn>;
  let el: HTMLElement;
  let http: HttpTestingController;
  let router: Router;

  const input = (id: string) => el.querySelector<HTMLInputElement>(`#${id}`)!;
  function type(id: string, value: string): void {
    input(id).value = value;
    input(id).dispatchEvent(new Event('input'));
  }
  async function submit(): Promise<void> {
    el.querySelector('form')!.dispatchEvent(new Event('submit'));
    await fixture.whenStable();
  }

  beforeEach(async () => {
    sessionStorage.clear();
    await TestBed.configureTestingModule({
      imports: [SignIn],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();
    fixture = TestBed.createComponent(SignIn);
    el = fixture.nativeElement;
    http = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
    await fixture.whenStable();
  });

  afterEach(() => http.verify());

  it('renders the form with a link to sign up', () => {
    expect(el.querySelector('h3')?.textContent).toContain('Sign In');
    expect(input('password').type).toBe('password');
    expect(el.querySelector('a[href="/signup"]')).not.toBeNull();
  });

  it('shows validation errors and sends nothing when the form is empty', async () => {
    await submit();
    fixture.detectChanges();
    expect(el.textContent).toContain('Email is required');
    expect(el.textContent).toContain('Password is required');
    http.expectNone('/api/v1/auth/login');
  });

  it('signs in and goes to /home', async () => {
    const navigate = vi.spyOn(router, 'navigateByUrl').mockResolvedValue(true);
    type('email', 'ada@example.com');
    type('password', 'pw-pw-pw-pw');
    await submit();

    http.expectOne('/api/v1/auth/login').flush({
      accessToken: 't', tokenType: 'bearer', expiresIn: 3600,
      user: { id: 1, name: 'Ada', email: 'ada@example.com', role: 'admin' },
    });
    await fixture.whenStable();
    expect(navigate).toHaveBeenCalledWith('/home');
  });

  it('shows the server message when the credentials are wrong', async () => {
    type('email', 'ada@example.com');
    type('password', 'wrong-wrong');
    await submit();

    http.expectOne('/api/v1/auth/login').flush(
      { title: 'Unauthorized', status: 401, detail: 'Invalid email or password.' },
      { status: 401, statusText: 'Unauthorized' },
    );
    fixture.detectChanges();
    expect(el.querySelector('[role="alert"]')?.textContent).toContain('Invalid email or password.');
  });
});
