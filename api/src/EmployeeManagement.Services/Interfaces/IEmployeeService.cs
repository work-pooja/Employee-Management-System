using EmployeeManagement.Domain;

namespace EmployeeManagement.Services.Interfaces;

public interface IEmployeeService
{
  Task<(IReadOnlyList<Employee> Items, int Total)> GetAllAsync(int page, int pageSize, CancellationToken ct);
  Task<Employee> GetByIdAsync(int id, CancellationToken ct);
  Task<Employee> CreateAsync(Employee employee, CancellationToken ct);
  Task<Employee> UpdateAsync(int id, Employee changes, CancellationToken ct);
  Task DeleteAsync(int id, CancellationToken ct);
}
