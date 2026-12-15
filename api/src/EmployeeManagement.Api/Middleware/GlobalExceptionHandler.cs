using EmployeeManagement.Services.Exceptions;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;

namespace EmployeeManagement.Api.Middleware;

public class GlobalExceptionHandler(ILogger<GlobalExceptionHandler> logger) : IExceptionHandler
{
  public async ValueTask<bool> TryHandleAsync(HttpContext context, Exception exception, CancellationToken ct)
  {
    var (status, title) = exception switch
    {
      NotFoundException => (StatusCodes.Status404NotFound, "Resource not found"),
      _ => (StatusCodes.Status500InternalServerError, "An unexpected error occurred"),
    };

    if (status == StatusCodes.Status500InternalServerError)
    {
      logger.LogError(exception, "Unhandled exception");
    }

    context.Response.StatusCode = status;
    await context.Response.WriteAsJsonAsync(new ProblemDetails
    {
      Status = status,
      Title = title,
      Detail = status == StatusCodes.Status500InternalServerError ? null : exception.Message,
      Instance = context.Request.Path,
    }, options: null, contentType: "application/problem+json", cancellationToken: ct);
    return true;
  }
}
