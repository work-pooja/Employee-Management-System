import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { AuthStore } from './auth-store';
import { adminGuard, authGuard, guestGuard } from './auth.guard';

describe('auth guards', () => {
  let router: Router;

  function setSession(role?: 'admin' | 'viewer'): void {
    sessionStorage.clear();
    if (role) {
      sessionStorage.setItem(
        'ems.session',
        JSON.stringify({ token: 't', user: { id: 1, name: 'N', email: 'n@example.com', role } }),
      );
    }
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    router = TestBed.inject(Router);
    TestBed.inject(AuthStore);
  }

  function run(guard: CanActivateFn, url = '/home'): boolean | UrlTree {
    return TestBed.runInInjectionContext(() =>
      guard({} as ActivatedRouteSnapshot, { url } as RouterStateSnapshot),
    ) as boolean | UrlTree;
  }

  it('authGuard sends signed-out users to /signin and remembers where they were going', () => {
    setSession();
    expect(router.serializeUrl(run(authGuard, '/home') as UrlTree)).toBe('/signin?returnUrl=%2Fhome');
  });

  it('authGuard lets signed-in users through', () => {
    setSession('viewer');
    expect(run(authGuard)).toBe(true);
  });

  it('guestGuard bounces signed-in users to /home and allows guests', () => {
    setSession('viewer');
    expect(router.serializeUrl(run(guestGuard) as UrlTree)).toBe('/home');
    setSession();
    expect(run(guestGuard)).toBe(true);
  });

  it('adminGuard allows admins, sends viewers home and guests to /signin', () => {
    setSession('admin');
    expect(run(adminGuard, '/add-employee')).toBe(true);
    setSession('viewer');
    expect(router.serializeUrl(run(adminGuard, '/add-employee') as UrlTree)).toBe('/home');
    setSession();
    expect(router.serializeUrl(run(adminGuard, '/add-employee') as UrlTree)).toContain('/signin');
  });
});
