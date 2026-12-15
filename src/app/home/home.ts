import { Component, OnInit, computed, inject } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { Router, RouterLink } from '@angular/router';
import { AuthStore } from '../../store/auth-store';
import { Employee, EmployeeStore } from '../../store/employee-store';

@Component({
  imports: [MatTableModule, RouterLink, MatIconModule],
  selector: 'app-home',
  styleUrl: './home.css',
  templateUrl: './home.html',
})
export class Home implements OnInit {
  private readonly authStore = inject(AuthStore);

  constructor(
    private readonly employeeStore: EmployeeStore,
    private readonly router: Router,
  ) {}

  ngOnInit(): void {
    this.employeeStore.load();
  }

  protected get loading() {
    return this.employeeStore.loading;
  }

  protected get error() {
    return this.employeeStore.error;
  }

  protected readonly user = this.authStore.user;
  protected readonly isAdmin = this.authStore.isAdmin;

  // Viewers can only read, so they do not get the Actions column (the API enforces this too).
  protected readonly displayedColumns = computed(() => {
    const columns = ['name', 'role', 'id', 'age', 'projects'];
    return this.isAdmin() ? [...columns, 'actions'] : columns;
  });

  signOut(): void {
    this.authStore.logout();
    this.employeeStore.employees.set([]);
    void this.router.navigate(['/signin']);
  }

  get dataSource() {
    return this.employeeStore.employees();
  }

  delete(id: number): void {
    this.employeeStore.delete(id);
  }

  edit(employee: Employee): void {
    void this.router.navigate(['/add-employee'], {
      queryParams: { id: employee.id },
    });
  }
}
