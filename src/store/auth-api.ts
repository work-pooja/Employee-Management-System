import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_BASE } from './employee-api';

export type Role = 'admin' | 'viewer';

export interface AuthUser {
  id: number;
  name: string;
  email: string;
  role: Role;
}

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput extends LoginInput {
  name: string;
}

export interface TokenResponse {
  accessToken: string;
  tokenType: string;
  /** Token lifetime in seconds. */
  expiresIn: number;
  user: AuthUser;
}

export const AUTH_URL = `${API_BASE}/auth`;

@Injectable({ providedIn: 'root' })
export class AuthApi {
  private readonly http = inject(HttpClient);

  register(input: RegisterInput): Observable<AuthUser> {
    return this.http.post<AuthUser>(`${AUTH_URL}/register`, input);
  }

  login(input: LoginInput): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${AUTH_URL}/login`, input);
  }
}
