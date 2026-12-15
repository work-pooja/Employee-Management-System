import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { EmployeeStore } from './employee-store';

const JOHN = { id: 1, name: 'John', role: 'Dev', age: 30, projects: ['A'] };

describe('EmployeeStore', () => {
  let store: EmployeeStore;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    store = TestBed.inject(EmployeeStore);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('loads employees from the versioned list endpoint', () => {
    store.load();
    expect(store.loading()).toBe(true);

    const req = http.expectOne((r) => r.url === '/api/v1/employees');
    expect(req.request.method).toBe('GET');
    expect(req.request.params.get('pageSize')).toBe('100');
    req.flush({ data: [JOHN], meta: { page: 1, pageSize: 100, total: 1 } });

    expect(store.employees()).toEqual([JOHN]);
    expect(store.loading()).toBe(false);
    expect(store.error()).toBeNull();
  });

  it('exposes a readable error when the API is unreachable', () => {
    store.load();
    http.expectOne((r) => r.url === '/api/v1/employees').error(new ProgressEvent('error'), { status: 0 });

    expect(store.error()).toContain('Cannot reach the server');
    expect(store.loading()).toBe(false);
  });

  it('adds the server-created employee (with its generated id) to the list', () => {
    store.add({ name: 'Sam', role: 'QA', age: 27, projects: ['B'] }).subscribe();

    const req = http.expectOne('/api/v1/employees');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).not.toHaveProperty('id');
    req.flush({ id: 7, name: 'Sam', role: 'QA', age: 27, projects: ['B'] }, { status: 201, statusText: 'Created' });

    expect(store.employees().map((e) => e.id)).toEqual([7]);
  });

  it('replaces an employee after a successful update', () => {
    store.employees.set([JOHN]);
    store.edit(1, { name: 'Johnny', role: 'Dev', age: 31, projects: ['A'] }).subscribe();

    const req = http.expectOne('/api/v1/employees/1');
    expect(req.request.method).toBe('PUT');
    req.flush({ ...JOHN, name: 'Johnny', age: 31 });

    expect(store.employees()[0].name).toBe('Johnny');
  });

  it('removes an employee only after the API confirms the delete', () => {
    store.employees.set([JOHN]);
    store.delete(1);
    expect(store.employees().length).toBe(1);

    http.expectOne('/api/v1/employees/1').flush(null, { status: 204, statusText: 'No Content' });
    expect(store.employees()).toEqual([]);
  });

  it('keeps the employee and shows the problem detail when delete fails', () => {
    store.employees.set([JOHN]);
    store.delete(1);

    http
      .expectOne('/api/v1/employees/1')
      .flush({ title: 'Resource not found', detail: 'Employee with id 1 was not found.' }, { status: 404, statusText: 'Not Found' });

    expect(store.employees().length).toBe(1);
    expect(store.error()).toBe('Employee with id 1 was not found.');
  });
});
