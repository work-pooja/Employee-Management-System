import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

export interface Employee {
  name: string;
  role: string;
  id: number;
  age: number;
  projects: string[];
}

/** Request body for create/update; ids are assigned by the server. */
export type EmployeeInput = Omit<Employee, 'id'>;

interface EmployeeList {
  data: Employee[];
}

/** Single place that defines the API version; bump it here when moving to v2. */
export const API_BASE = '/api/v1';
const EMPLOYEES_URL = `${API_BASE}/employees`;
const MAX_PAGE_SIZE = 100;

@Injectable({ providedIn: 'root' })
export class EmployeeApi {
  private readonly http = inject(HttpClient);

  list(): Observable<Employee[]> {
    return this.http
      .get<EmployeeList>(EMPLOYEES_URL, { params: { page: 1, pageSize: MAX_PAGE_SIZE } })
      .pipe(map((response) => response.data));
  }

  get(id: number): Observable<Employee> {
    return this.http.get<Employee>(`${EMPLOYEES_URL}/${id}`);
  }

  create(input: EmployeeInput): Observable<Employee> {
    return this.http.post<Employee>(EMPLOYEES_URL, input);
  }

  update(id: number, input: EmployeeInput): Observable<Employee> {
    return this.http.put<Employee>(`${EMPLOYEES_URL}/${id}`, input);
  }

  remove(id: number): Observable<void> {
    return this.http.delete<void>(`${EMPLOYEES_URL}/${id}`);
  }
}

/** Turns an HTTP failure (RFC 7807 problem details) into a message fit for the UI. */
export function apiErrorMessage(error: unknown): string {
  if (!(error instanceof HttpErrorResponse)) {
    return 'Something went wrong. Please try again.';
  }
  if (error.status === 0) {
    return 'Cannot reach the server. Please check that the API is running.';
  }
  const problem = error.error as { errors?: Record<string, string[]>; detail?: string; title?: string } | null;
  if (problem?.errors) {
    return Object.values(problem.errors).flat().join(' ');
  }
  return problem?.detail ?? problem?.title ?? `Request failed (${error.status}).`;
}
