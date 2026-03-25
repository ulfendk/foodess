using ClosedXML.Excel;
using Foodess.Core.Entities;
using Foodess.Infrastructure.Data;
using Microsoft.EntityFrameworkCore;

if (args.Length < 1)
{
    Console.WriteLine("Usage: Foodess.DataImport <path-to-frida.xlsx> [version]");
    Console.WriteLine("  Downloads: https://frida.fooddata.dk/data");
    return 1;
}

var xlsxPath = args[0];
var version = args.Length > 1 ? args[1] : "unknown";

if (!File.Exists(xlsxPath))
{
    Console.Error.WriteLine($"File not found: {xlsxPath}");
    return 1;
}

var dbPath = Environment.GetEnvironmentVariable("FOODESS_DB")
    ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".foodess", "foodess.db");

Directory.CreateDirectory(Path.GetDirectoryName(dbPath)!);

var options = new DbContextOptionsBuilder<FoodessDbContext>()
    .UseSqlite($"Data Source={dbPath}")
    .Options;

using var db = new FoodessDbContext(options);
db.Database.EnsureCreated();

Console.WriteLine($"Importing FRIDA data from: {xlsxPath}");
Console.WriteLine($"Database: {dbPath}");

using var workbook = new XLWorkbook(xlsxPath);
var result = await ImportFridaAsync(db, workbook, version);

Console.WriteLine($"Imported: {result.groups} food groups, {result.nutrients} nutrients, {result.foods} foods, {result.values} nutrient values");
return 0;

static async Task<(int groups, int nutrients, int foods, int values)> ImportFridaAsync(
    FoodessDbContext db, XLWorkbook wb, string version)
{
    var foodGroups = ReadFoodGroups(wb);
    var nutrients = ReadParameters(wb);
    var (foods, foodNutrients) = ReadFoodsAndValues(wb, version);

    // Upsert food groups
    foreach (var fg in foodGroups)
    {
        var existing = await db.FoodGroups.FindAsync(fg.Id);
        if (existing == null)
            db.FoodGroups.Add(fg);
        else
            existing.Name = fg.Name;
    }

    // Upsert nutrients
    foreach (var n in nutrients)
    {
        var existing = await db.Nutrients.FindAsync(n.Id);
        if (existing == null)
            db.Nutrients.Add(n);
        else
        {
            existing.Name = n.Name;
            existing.NameEn = n.NameEn;
            existing.Unit = n.Unit;
            existing.SortOrder = n.SortOrder;
        }
    }

    await db.SaveChangesAsync();

    // Upsert foods
    foreach (var f in foods)
    {
        var existing = await db.Foods.FindAsync(f.Id);
        if (existing == null)
            db.Foods.Add(f);
        else
        {
            existing.Name = f.Name;
            existing.NameEn = f.NameEn;
            existing.FoodGroupId = f.FoodGroupId;
            existing.FridaVersion = f.FridaVersion;
        }
    }

    await db.SaveChangesAsync();

    // Remove old values, insert new
    var foodIds = foods.Select(f => f.Id).ToHashSet();
    var existingValues = await db.FoodNutrients.Where(fn => foodIds.Contains(fn.FoodId)).ToListAsync();
    db.FoodNutrients.RemoveRange(existingValues);
    db.FoodNutrients.AddRange(foodNutrients);

    db.FridaImportLogs.Add(new FridaImportLog
    {
        Version = version,
        FoodsCount = foods.Count,
        Notes = $"Imported from FRIDA Excel"
    });

    await db.SaveChangesAsync();

    return (foodGroups.Count, nutrients.Count, foods.Count, foodNutrients.Count);
}

static List<FoodGroup> ReadFoodGroups(XLWorkbook wb)
{
    var groups = new List<FoodGroup>();
    var ws = wb.Worksheets.FirstOrDefault(w => w.Name.Contains("FoodGroup", StringComparison.OrdinalIgnoreCase));
    if (ws == null) return groups;

    var rows = ws.RowsUsed().Skip(1); // Skip header
    foreach (var row in rows)
    {
        var id = (int?)row.Cell(1).Value.GetUnifiedNumber();
        var name = row.Cell(2).Value.ToString().Trim();
        if (id.HasValue && !string.IsNullOrWhiteSpace(name))
            groups.Add(new FoodGroup { Id = id.Value, Name = name });
    }
    return groups;
}

static List<Nutrient> ReadParameters(XLWorkbook wb)
{
    var nutrients = new List<Nutrient>();
    var ws = wb.Worksheets.FirstOrDefault(w => w.Name.Contains("Parameter", StringComparison.OrdinalIgnoreCase));
    if (ws == null) return nutrients;

    var rows = ws.RowsUsed().Skip(1);
    foreach (var row in rows)
    {
        var id = (int?)row.Cell(1).Value.GetUnifiedNumber();
        if (!id.HasValue) continue;

        var sortOrder = row.Cell(5).Value;
        nutrients.Add(new Nutrient
        {
            Id = id.Value,
            Name = row.Cell(2).Value.ToString().Trim(),
            NameEn = row.Cell(3).Value.ToString().Trim(),
            Unit = row.Cell(4).Value.ToString().Trim(),
            SortOrder = sortOrder.IsNumber ? (int)sortOrder.GetNumber() : 0
        });
    }
    return nutrients;
}

static (List<Food> foods, List<FoodNutrient> values) ReadFoodsAndValues(XLWorkbook wb, string version)
{
    var foods = new List<Food>();
    var values = new List<FoodNutrient>();

    // Find main data sheet
    var ws = wb.Worksheets.FirstOrDefault(w =>
        w.Name.Equals("FoodData", StringComparison.OrdinalIgnoreCase) ||
        w.Name.Equals("Data", StringComparison.OrdinalIgnoreCase) ||
        w.Name.Equals("Foods", StringComparison.OrdinalIgnoreCase))
        ?? wb.Worksheets.FirstOrDefault(w =>
            !w.Name.Contains("FoodGroup", StringComparison.OrdinalIgnoreCase) &&
            !w.Name.Contains("Parameter", StringComparison.OrdinalIgnoreCase));

    if (ws == null) return (foods, values);

    var headerRow = ws.Row(1);
    var headers = headerRow.CellsUsed().Select(c => c.Value.ToString()).ToList();

    // Find nutrient columns (numeric headers = parameter IDs)
    var nutrientCols = new List<(int colIndex, int parameterId)>();
    for (int i = 0; i < headers.Count; i++)
    {
        if (int.TryParse(headers[i], out var pid))
            nutrientCols.Add((i + 1, pid)); // 1-based column index
    }

    foreach (var row in ws.RowsUsed().Skip(1))
    {
        var foodId = (int?)row.Cell(1).Value.GetUnifiedNumber();
        if (!foodId.HasValue) continue;

        var food = new Food
        {
            Id = foodId.Value,
            Name = row.Cell(2).Value.ToString().Trim(),
            NameEn = row.Cell(3).Value.ToString().Trim(),
            FoodGroupId = (int?)row.Cell(4).Value.GetUnifiedNumber(),
            FridaVersion = version
        };
        foods.Add(food);

        foreach (var (colIndex, parameterId) in nutrientCols)
        {
            var cellValue = row.Cell(colIndex).Value;
            double? value = null;

            if (cellValue.IsNumber)
                value = cellValue.GetNumber();
            else if (double.TryParse(cellValue.ToString().Replace(",", "."), out var parsed))
                value = parsed;

            values.Add(new FoodNutrient
            {
                FoodId = foodId.Value,
                NutrientId = parameterId,
                Value = value
            });
        }
    }

    return (foods, values);
}
