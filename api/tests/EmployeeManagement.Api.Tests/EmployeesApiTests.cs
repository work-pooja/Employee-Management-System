using System.Net;
using System.Net.Http.Json;
using EmployeeManagement.Api.Dtos.V1;
using EmployeeManagement.Data;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace EmployeeManagement.Api.Tests;

public class EmployeesApiTests : IClassFixture<EmployeesApiTests.Factory>
{
  public class Factory : WebApplicationFactory<Program>
  {
    private readonly SqliteConnection _connection = new("Data Source=:memory:");

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
      _connection.Open();
      builder.UseEnvironment("Testing");
      builder.ConfigureServices(services =>
      {
        services.RemoveAll<DbContextOptions<AppDbContext>>();
        services.AddDbContext<AppDbContext>(o => o.UseSqlite(_connection));
        using var scope = services.BuildServiceProvider().CreateScope();
        scope.ServiceProvider.GetRequiredService<AppDbContext>().Database.Migrate();
      });
    }

    protected override void Dispose(bool disposing)
    {
      base.Dispose(disposing);
      if (disposing) _connection.Dispose();
    }
  }

  private readonly HttpClient _client;

  public EmployeesApiTests(Factory factory) => _client = factory.CreateClient();

  private static EmployeeRequest Valid(string name = "Test User") =>
      new() { Name = name, Role = "Engineer", Age = 29, Projects = ["Frontend"] };

  [Fact]
  public async Task UnversionedRoute_IsNotServed()
  {
    var response = await _client.GetAsync("/api/employees");
    Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
  }

  [Fact]
  public async Task GetAll_ReturnsSeededEmployeesWithPagingMeta()
  {
    var page = await _client.GetFromJsonAsync<PagedResponse<EmployeeResponse>>("/api/v1/employees?page=1&pageSize=2");

    Assert.NotNull(page);
    Assert.Equal(2, page.Data.Count);
    Assert.Equal(2, page.Meta.PageSize);
    Assert.True(page.Meta.Total >= 3);
  }

  [Fact]
  public async Task GetAll_InvalidPaging_Returns400()
  {
    var response = await _client.GetAsync("/api/v1/employees?page=0");
    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
  }

  [Fact]
  public async Task Create_ThenGetUpdateDelete_RoundTrip()
  {
    var post = await _client.PostAsJsonAsync("/api/v1/employees", Valid());
    Assert.Equal(HttpStatusCode.Created, post.StatusCode);
    Assert.NotNull(post.Headers.Location);
    var created = await post.Content.ReadFromJsonAsync<EmployeeResponse>();
    Assert.NotNull(created);

    var put = await _client.PutAsJsonAsync($"/api/v1/employees/{created.Id}", Valid("Renamed"));
    Assert.Equal(HttpStatusCode.OK, put.StatusCode);
    Assert.Equal("Renamed", (await put.Content.ReadFromJsonAsync<EmployeeResponse>())!.Name);

    Assert.Equal(HttpStatusCode.NoContent, (await _client.DeleteAsync($"/api/v1/employees/{created.Id}")).StatusCode);
    Assert.Equal(HttpStatusCode.NotFound, (await _client.GetAsync($"/api/v1/employees/{created.Id}")).StatusCode);
  }

  [Fact]
  public async Task Create_Invalid_Returns400()
  {
    var response = await _client.PostAsJsonAsync("/api/v1/employees", new EmployeeRequest { Name = "", Role = "x", Age = 5 });
    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
  }

  [Fact]
  public async Task GetById_Missing_Returns404ProblemDetails()
  {
    var response = await _client.GetAsync("/api/v1/employees/9999");
    Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    Assert.Contains("problem", response.Content.Headers.ContentType!.MediaType);
  }
}
