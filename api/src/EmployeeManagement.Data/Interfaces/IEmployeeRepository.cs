using EmployeeManagement.Domain;

namespace EmployeeManagement.Data.Interfaces;

public interface IEmployeeRepository
{
  Task<(IReadOnlyList<Employee> Items, int Total)> GetPagedAsync(int page, int pageSize, CancellationToken ct);
  Task<Employee?> GetByIdAsync(int id, CancellationToken ct);
  Task<Employee> AddAsync(Employee employee, CancellationToken ct);
  Task UpdateAsync(Employee employee, CancellationToken ct);
  Task DeleteAsync(Employee employee, CancellationToken ct);
}
