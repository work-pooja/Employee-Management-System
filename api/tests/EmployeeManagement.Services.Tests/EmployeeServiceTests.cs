using EmployeeManagement.Data.Interfaces;
using EmployeeManagement.Domain;
using EmployeeManagement.Services;
using EmployeeManagement.Services.Exceptions;
using Moq;

namespace EmployeeManagement.Services.Tests;

public class EmployeeServiceTests
{
  private readonly Mock<IEmployeeRepository> _repo = new();
  private readonly EmployeeService _service;

  public EmployeeServiceTests() => _service = new EmployeeService(_repo.Object);

  [Fact]
  public async Task GetById_Missing_ThrowsNotFound()
  {
    _repo.Setup(r => r.GetByIdAsync(9, It.IsAny<CancellationToken>())).ReturnsAsync((Employee?)null);

    await Assert.ThrowsAsync<NotFoundException>(() => _service.GetByIdAsync(9, default));
  }

  [Fact]
  public async Task Create_ResetsIdSoDatabaseAssignsIt()
  {
    _repo.Setup(r => r.AddAsync(It.IsAny<Employee>(), It.IsAny<CancellationToken>()))
        .ReturnsAsync((Employee e, CancellationToken _) => e);

    var created = await _service.CreateAsync(new Employee { Id = 42, Name = "A", Role = "B", Age = 20 }, default);

    Assert.Equal(0, created.Id);
  }

  [Fact]
  public async Task Update_AppliesChangesAndKeepsId()
  {
    var existing = new Employee { Id = 1, Name = "Old", Role = "Dev", Age = 30, Projects = ["X"] };
    _repo.Setup(r => r.GetByIdAsync(1, It.IsAny<CancellationToken>())).ReturnsAsync(existing);

    var updated = await _service.UpdateAsync(1, new Employee { Name = "New", Role = "Lead", Age = 31, Projects = ["Y"] }, default);

    Assert.Equal(1, updated.Id);
    Assert.Equal("New", updated.Name);
    Assert.Equal(["Y"], updated.Projects);
    _repo.Verify(r => r.UpdateAsync(existing, It.IsAny<CancellationToken>()), Times.Once);
  }

  [Fact]
  public async Task Delete_Missing_ThrowsNotFound_AndDoesNotDelete()
  {
    _repo.Setup(r => r.GetByIdAsync(5, It.IsAny<CancellationToken>())).ReturnsAsync((Employee?)null);

    await Assert.ThrowsAsync<NotFoundException>(() => _service.DeleteAsync(5, default));
    _repo.Verify(r => r.DeleteAsync(It.IsAny<Employee>(), It.IsAny<CancellationToken>()), Times.Never);
  }
}
