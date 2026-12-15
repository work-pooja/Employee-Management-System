using Asp.Versioning;
using EmployeeManagement.Api.Dtos.V1;
using EmployeeManagement.Api.Mapping;
using EmployeeManagement.Services.Interfaces;
using Microsoft.AspNetCore.Mvc;

namespace EmployeeManagement.Api.Controllers.V1;

[ApiController]
[ApiVersion("1.0")]
[Route("api/v{version:apiVersion}/employees")]
public class EmployeesController(IEmployeeService service) : ControllerBase
{
  private const int MaxPageSize = 100;

  [HttpGet]
  [ProducesResponseType<PagedResponse<EmployeeResponse>>(StatusCodes.Status200OK)]
  [ProducesResponseType<ProblemDetails>(StatusCodes.Status400BadRequest)]
  public async Task<ActionResult<PagedResponse<EmployeeResponse>>> GetAll(
      [FromQuery] int page = 1, [FromQuery] int pageSize = 20, CancellationToken ct = default)
  {
    if (page < 1 || pageSize < 1 || pageSize > MaxPageSize)
    {
      return Problem(
          detail: $"page must be >= 1 and pageSize must be between 1 and {MaxPageSize}.",
          statusCode: StatusCodes.Status400BadRequest);
    }

    var (items, total) = await service.GetAllAsync(page, pageSize, ct);
    return Ok(new PagedResponse<EmployeeResponse>(
        items.Select(e => e.ToResponse()).ToList(),
        new PageMeta(page, pageSize, total)));
  }

  [HttpGet("{id:int}")]
  [ProducesResponseType<EmployeeResponse>(StatusCodes.Status200OK)]
  [ProducesResponseType<ProblemDetails>(StatusCodes.Status404NotFound)]
  public async Task<ActionResult<EmployeeResponse>> GetById(int id, CancellationToken ct)
      => Ok((await service.GetByIdAsync(id, ct)).ToResponse());

  [HttpPost]
  [ProducesResponseType<EmployeeResponse>(StatusCodes.Status201Created)]
  [ProducesResponseType<ValidationProblemDetails>(StatusCodes.Status400BadRequest)]
  public async Task<ActionResult<EmployeeResponse>> Create([FromBody] EmployeeRequest request, CancellationToken ct)
  {
    var created = await service.CreateAsync(request.ToEntity(), ct);
    return CreatedAtAction(nameof(GetById), new { version = "1", id = created.Id }, created.ToResponse());
  }

  [HttpPut("{id:int}")]
  [ProducesResponseType<EmployeeResponse>(StatusCodes.Status200OK)]
  [ProducesResponseType<ValidationProblemDetails>(StatusCodes.Status400BadRequest)]
  [ProducesResponseType<ProblemDetails>(StatusCodes.Status404NotFound)]
  public async Task<ActionResult<EmployeeResponse>> Update(int id, [FromBody] EmployeeRequest request, CancellationToken ct)
      => Ok((await service.UpdateAsync(id, request.ToEntity(), ct)).ToResponse());

  [HttpDelete("{id:int}")]
  [ProducesResponseType(StatusCodes.Status204NoContent)]
  [ProducesResponseType<ProblemDetails>(StatusCodes.Status404NotFound)]
  public async Task<IActionResult> Delete(int id, CancellationToken ct)
  {
    await service.DeleteAsync(id, ct);
    return NoContent();
  }
}
