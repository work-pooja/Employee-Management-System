using System.ComponentModel.DataAnnotations;

namespace EmployeeManagement.Api.Dtos.V1;

public record EmployeeResponse(int Id, string Name, string Role, int Age, IReadOnlyList<string> Projects);

public record EmployeeRequest
{
  [Required, StringLength(100, MinimumLength = 1)]
  public string Name { get; init; } = string.Empty;

  [Required, StringLength(100, MinimumLength = 1)]
  public string Role { get; init; } = string.Empty;

  [Range(16, 100)]
  public int Age { get; init; }

  [Required, MinLength(1)]
  public List<string> Projects { get; init; } = [];
}

public record PageMeta(int Page, int PageSize, int Total);

public record PagedResponse<T>(IReadOnlyList<T> Data, PageMeta Meta);
