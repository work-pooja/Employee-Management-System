using EmployeeManagement.Data.Interfaces;
using EmployeeManagement.Domain;
using Microsoft.EntityFrameworkCore;

namespace EmployeeManagement.Data.Repositories;

public class EmployeeRepository(AppDbContext db) : IEmployeeRepository
{
  public async Task<(IReadOnlyList<Employee> Items, int Total)> GetPagedAsync(int page, int pageSize, CancellationToken ct)
  {
    var total = await db.Employees.CountAsync(ct);
    var items = await db.Employees
        .AsNoTracking()
        .OrderBy(e => e.Id)
        .Skip((page - 1) * pageSize)
        .Take(pageSize)
        .ToListAsync(ct);
    return (items, total);
  }

  public Task<Employee?> GetByIdAsync(int id, CancellationToken ct)
      => db.Employees.FirstOrDefaultAsync(e => e.Id == id, ct);

  public async Task<Employee> AddAsync(Employee employee, CancellationToken ct)
  {
    db.Employees.Add(employee);
    await db.SaveChangesAsync(ct);
    return employee;
  }

  public async Task UpdateAsync(Employee employee, CancellationToken ct)
  {
    db.Employees.Update(employee);
    await db.SaveChangesAsync(ct);
  }

  public async Task DeleteAsync(Employee employee, CancellationToken ct)
  {
    db.Employees.Remove(employee);
    await db.SaveChangesAsync(ct);
  }
}
