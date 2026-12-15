namespace EmployeeManagement.Domain;

public class Employee
{
  public int Id { get; set; }
  public string Name { get; set; } = string.Empty;
  public string Role { get; set; } = string.Empty;
  public int Age { get; set; }
  public List<string> Projects { get; set; } = [];
}
