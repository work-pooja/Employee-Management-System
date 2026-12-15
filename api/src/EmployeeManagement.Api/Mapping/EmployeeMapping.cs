using EmployeeManagement.Api.Dtos.V1;
using EmployeeManagement.Domain;

namespace EmployeeManagement.Api.Mapping;

public static class EmployeeMapping
{
  public static EmployeeResponse ToResponse(this Employee e)
      => new(e.Id, e.Name, e.Role, e.Age, e.Projects);

  public static Employee ToEntity(this EmployeeRequest r)
      => new() { Name = r.Name.Trim(), Role = r.Role.Trim(), Age = r.Age, Projects = r.Projects };
}
