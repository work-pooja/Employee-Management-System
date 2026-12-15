using System.Text.Json;
using EmployeeManagement.Domain;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.ChangeTracking;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace EmployeeManagement.Data.Configurations;

public class EmployeeConfiguration : IEntityTypeConfiguration<Employee>
{
  public void Configure(EntityTypeBuilder<Employee> builder)
  {
    builder.ToTable("Employees");
    builder.HasKey(e => e.Id);
    builder.Property(e => e.Name).IsRequired().HasMaxLength(100);
    builder.Property(e => e.Role).IsRequired().HasMaxLength(100);

    // Projects is stored as a JSON array in a single column.
    builder.Property(e => e.Projects)
        .HasConversion(
            v => JsonSerializer.Serialize(v, (JsonSerializerOptions?)null),
            v => JsonSerializer.Deserialize<List<string>>(v, (JsonSerializerOptions?)null) ?? new List<string>(),
            new ValueComparer<List<string>>(
                (a, b) => a!.SequenceEqual(b!),
                v => v.Aggregate(0, (hash, item) => HashCode.Combine(hash, item.GetHashCode())),
                v => v.ToList()));

    builder.HasData(
        new Employee { Id = 1, Name = "John Doe", Role = "Software Engineer", Age = 30, Projects = ["Project A", "Project B"] },
        new Employee { Id = 2, Name = "Jane Smith", Role = "Product Manager", Age = 35, Projects = ["Project C"] },
        new Employee { Id = 3, Name = "Alice Johnson", Role = "UX Designer", Age = 28, Projects = ["Project D", "Project E"] });
  }
}
