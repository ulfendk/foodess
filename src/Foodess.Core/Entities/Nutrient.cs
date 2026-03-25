namespace Foodess.Core.Entities;

public class Nutrient
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string? NameEn { get; set; }
    public string Unit { get; set; } = "g";
    public int SortOrder { get; set; }

    public ICollection<FoodNutrient> FoodNutrients { get; set; } = [];
}
