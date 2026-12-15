namespace EmployeeManagement.Services.Exceptions;

public class NotFoundException(string message) : Exception(message)
{
  public static NotFoundException ForEmployee(int id) => new($"Employee with id {id} was not found.");
}
