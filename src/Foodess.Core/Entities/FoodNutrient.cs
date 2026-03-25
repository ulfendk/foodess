namespace Foodess.Core.Entities;

/// <summary>
/// Nutritional value per 100g edible part, as provided by FRIDA.
/// </summary>
public class FoodNutrient
{
    public int FoodId { get; set; }
    public int NutrientId { get; set; }
    public double? Value { get; set; }

    public Food Food { get; set; } = null!;
    public Nutrient Nutrient { get; set; } = null!;
}
