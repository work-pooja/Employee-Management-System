using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

#pragma warning disable CA1814 // Prefer jagged arrays over multidimensional

namespace EmployeeManagement.Data.Migrations
{
  /// <inheritdoc />
  public partial class InitialCreate : Migration
  {
    /// <inheritdoc />
    protected override void Up(MigrationBuilder migrationBuilder)
    {
      migrationBuilder.CreateTable(
          name: "Employees",
          columns: table => new
          {
            Id = table.Column<int>(type: "INTEGER", nullable: false)
                  .Annotation("Sqlite:Autoincrement", true),
            Name = table.Column<string>(type: "TEXT", maxLength: 100, nullable: false),
            Role = table.Column<string>(type: "TEXT", maxLength: 100, nullable: false),
            Age = table.Column<int>(type: "INTEGER", nullable: false),
            Projects = table.Column<string>(type: "TEXT", nullable: false)
          },
          constraints: table =>
          {
            table.PrimaryKey("PK_Employees", x => x.Id);
          });

      migrationBuilder.InsertData(
          table: "Employees",
          columns: new[] { "Id", "Age", "Name", "Projects", "Role" },
          values: new object[,]
          {
                    { 1, 30, "John Doe", "[\"Project A\",\"Project B\"]", "Software Engineer" },
                    { 2, 35, "Jane Smith", "[\"Project C\"]", "Product Manager" },
                    { 3, 28, "Alice Johnson", "[\"Project D\",\"Project E\"]", "UX Designer" }
          });
    }

    /// <inheritdoc />
    protected override void Down(MigrationBuilder migrationBuilder)
    {
      migrationBuilder.DropTable(
          name: "Employees");
    }
  }
}
