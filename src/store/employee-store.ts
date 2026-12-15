import { Injectable, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { Employee, EmployeeApi, EmployeeInput, apiErrorMessage } from './employee-api';

export type { Employee, EmployeeInput } from './employee-api';

@Injectable({
  providedIn: 'root',
})
export class EmployeeStore {
  private readonly api = inject(EmployeeApi);

  readonly employees = signal<Employee[]>([]);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  load(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api.list().subscribe({
      next: (employees) => {
        this.employees.set(employees);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(apiErrorMessage(err));
        this.loading.set(false);
      },
    });
  }

  getById(id: number): Observable<Employee> {
    return this.api.get(id);
  }

  add(input: EmployeeInput): Observable<Employee> {
    return this.api
      .create(input)
      .pipe(tap((created) => this.employees.update((current) => [...current, created])));
  }

  edit(id: number, input: EmployeeInput): Observable<Employee> {
    return this.api
      .update(id, input)
      .pipe(
        tap((updated) =>
          this.employees.update((current) => current.map((e) => (e.id === updated.id ? updated : e))),
        ),
      );
  }

  delete(id: number): void {
    this.error.set(null);
    this.api.remove(id).subscribe({
      next: () => this.employees.update((current) => current.filter((e) => e.id !== id)),
      error: (err) => this.error.set(apiErrorMessage(err)),
    });
  }
}
