import { Component, signal } from '@angular/core';
import { FormField, form, required } from '@angular/forms/signals';
import { ActivatedRoute, Router } from '@angular/router';
import { apiErrorMessage } from '../../store/employee-api';
import { EmployeeInput, EmployeeStore } from '../../store/employee-store';

interface EmployeeFormModel {
  name: string;
  id: number;
  role: string;
  age: number;
  projects: string;
}

@Component({
  selector: 'app-add-employee',
  standalone: true,
  imports: [FormField],
  styleUrl: './add-employee.css',
  templateUrl: './add-employee.html',
})
export class AddEmployee {
  isEdit = false;
  protected readonly saving = signal(false);
  protected readonly submitError = signal<string | null>(null);

  constructor(
    private readonly employeeStore: EmployeeStore,
    private readonly route: ActivatedRoute,
    private readonly router: Router,
  ) {
    this.route.queryParamMap.subscribe((params) => {
      const id = Number(params.get('id'));
      this.isEdit = Boolean(id);
      this.showAddEditEmployee(this.isEdit, id);
    });
  }

  protected readonly model = signal<EmployeeFormModel>({
    name: '',
    id: 0,
    role: '',
    age: 0,
    projects: '',
  });

  protected readonly userForm = form(this.model, (employee) => {
    required(employee.name, { message: 'Name is required' });
    required(employee.role, { message: 'Role is required' });
    required(employee.age, { message: 'Age is required' });
    required(employee.projects, { message: 'Project is required' });
  });

  submit(): void {
    if (this.userForm().invalid() || this.saving()) {
      return;
    }

    const { name, role, age, projects, id } = this.model();
    const input: EmployeeInput = {
      name,
      role,
      age: Number(age),
      projects: projects ? [projects] : [],
    };

    this.saving.set(true);
    this.submitError.set(null);
    const request = this.isEdit ? this.employeeStore.edit(id, input) : this.employeeStore.add(input);
    request.subscribe({
      next: () => void this.router.navigate(['/home']),
      error: (err) => {
        this.saving.set(false);
        this.submitError.set(apiErrorMessage(err));
      },
    });
  }

  showAddEditEmployee(isEdit: boolean, id: number): void {
    this.isEdit = isEdit;

    if (!isEdit || !id) {
      this.model.set({
        name: '',
        id: 0,
        role: '',
        age: 0,
        projects: '',
      });
      return;
    }

    const existing = this.employeeStore.employees().find((item) => item.id === id);
    if (existing) {
      this.fillForm(existing);
      return;
    }

    // Opened directly (e.g. page refresh) before the list was loaded.
    this.employeeStore.getById(id).subscribe({
      next: (employee) => this.fillForm(employee),
      error: (err) => this.submitError.set(apiErrorMessage(err)),
    });
  }

  private fillForm(employee: { id: number; name: string; role: string; age: number; projects: string[] }): void {
    this.model.set({
      name: employee.name,
      id: employee.id,
      role: employee.role,
      age: employee.age,
      projects: employee.projects[0] ?? '',
    });
  }
}
