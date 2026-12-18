import { Component, inject, signal } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { FormField, email, form, maxLength, minLength, required, validate } from '@angular/forms/signals';
import { Router, RouterLink } from '@angular/router';
import { AuthStore } from '../../store/auth-store';
import { apiErrorMessage } from '../../store/employee-api';

interface SignUpModel {
  name: string;
  email: string;
  password: string;
  confirmPassword: string;
}

@Component({
  selector: 'app-sign-up',
  standalone: true,
  imports: [FormField, MatIconModule, RouterLink],
  styleUrl: './sign-up.css',
  templateUrl: './sign-up.html',
})
export class SignUp {
  private readonly auth = inject(AuthStore);
  private readonly router = inject(Router);

  protected readonly saving = signal(false);
  protected readonly showPassword = signal(false);
  protected readonly submitError = signal<string | null>(null);

  protected readonly model = signal<SignUpModel>({
    name: '',
    email: '',
    password: '',
    confirmPassword: '',
  });

  protected readonly signUpForm = form(this.model, (account) => {
    required(account.name, { message: 'Name is required' });
    maxLength(account.name, 100, { message: 'Name must be 100 characters or fewer' });
    required(account.email, { message: 'Email is required' });
    email(account.email, { message: 'Enter a valid email address' });
    required(account.password, { message: 'Password is required' });
    minLength(account.password, 8, { message: 'Password must be at least 8 characters' });
    maxLength(account.password, 128, { message: 'Password must be 128 characters or fewer' });
    required(account.confirmPassword, { message: 'Please confirm your password' });
    validate(account.confirmPassword, ({ value, valueOf }) =>
      value() !== valueOf(account.password)
        ? { kind: 'passwordMismatch', message: 'Passwords do not match' }
        : undefined,
    );
  });

  protected togglePassword(): void {
    this.showPassword.update((visible) => !visible);
  }

  submit(): void {
    this.signUpForm().markAsTouched();
    if (this.signUpForm().invalid() || this.saving()) {
      return;
    }

    const { name, email, password } = this.model();
    this.saving.set(true);
    this.submitError.set(null);
    this.auth.signUp({ name, email, password }).subscribe({
      next: () => void this.router.navigate(['/home']),
      error: (err) => {
        this.saving.set(false);
        this.submitError.set(apiErrorMessage(err));
      },
    });
  }
}
