import { Component, inject, signal } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { FormField, email, form, required } from '@angular/forms/signals';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AuthStore } from '../../store/auth-store';
import { apiErrorMessage } from '../../store/employee-api';

interface SignInModel {
  email: string;
  password: string;
}

@Component({
  selector: 'app-sign-in',
  standalone: true,
  imports: [FormField, MatIconModule, RouterLink],
  styleUrl: './sign-in.css',
  templateUrl: './sign-in.html',
})
export class SignIn {
  private readonly auth = inject(AuthStore);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  protected readonly saving = signal(false);
  protected readonly showPassword = signal(false);
  protected readonly submitError = signal<string | null>(null);

  protected readonly model = signal<SignInModel>({ email: '', password: '' });

  protected readonly signInForm = form(this.model, (credentials) => {
    required(credentials.email, { message: 'Email is required' });
    email(credentials.email, { message: 'Enter a valid email address' });
    required(credentials.password, { message: 'Password is required' });
  });

  protected togglePassword(): void {
    this.showPassword.update((visible) => !visible);
  }

  submit(): void {
    this.signInForm().markAsTouched();
    if (this.signInForm().invalid() || this.saving()) {
      return;
    }

    this.saving.set(true);
    this.submitError.set(null);
    this.auth.login(this.model()).subscribe({
      next: () => void this.router.navigateByUrl(this.returnUrl()),
      error: (err) => {
        this.saving.set(false);
        this.submitError.set(apiErrorMessage(err));
      },
    });
  }

  /** Only follow same-site paths, so a crafted link cannot redirect to another origin. */
  private returnUrl(): string {
    const url = this.route.snapshot.queryParamMap.get('returnUrl');
    return url && url.startsWith('/') && !url.startsWith('//') ? url : '/home';
  }
}
