namespace Foodess.Core.Entities;

public class FridaImportLog
{
    public int Id { get; set; }
    public DateTime ImportedAt { get; set; } = DateTime.UtcNow;
    public string? Version { get; set; }
    public int FoodsCount { get; set; }
    public string? Notes { get; set; }
}
