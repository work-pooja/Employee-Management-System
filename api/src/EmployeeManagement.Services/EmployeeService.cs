using EmployeeManagement.Data.Interfaces;
using EmployeeManagement.Domain;
using EmployeeManagement.Services.Exceptions;
using EmployeeManagement.Services.Interfaces;

namespace EmployeeManagement.Services;

public class EmployeeService(IEmployeeRepository repository) : IEmployeeService
{
  public Task<(IReadOnlyList<Employee> Items, int Total)> GetAllAsync(int page, int pageSize, CancellationToken ct)
      => repository.GetPagedAsync(page, pageSize, ct);

  public async Task<Employee> GetByIdAsync(int id, CancellationToken ct)
      => await repository.GetByIdAsync(id, ct) ?? throw NotFoundException.ForEmployee(id);

  public Task<Employee> CreateAsync(Employee employee, CancellationToken ct)
  {
    employee.Id = 0; // ids are assigned by the database
    return repository.AddAsync(employee, ct);
  }

  public async Task<Employee> UpdateAsync(int id, Employee changes, CancellationToken ct)
  {
    var existing = await GetByIdAsync(id, ct);
    existing.Name = changes.Name;
    existing.Role = changes.Role;
    existing.Age = changes.Age;
    existing.Projects = changes.Projects;
    await repository.UpdateAsync(existing, ct);
    return existing;
  }

  public async Task DeleteAsync(int id, CancellationToken ct)
  {
    var existing = await GetByIdAsync(id, ct);
    await repository.DeleteAsync(existing, ct);
  }
}
