namespace Foodess.Core.Entities;

public class Food
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string? NameEn { get; set; }
    public int? FoodGroupId { get; set; }
    public string? FridaVersion { get; set; }

    public FoodGroup? FoodGroup { get; set; }
    public ICollection<FoodNutrient> FoodNutrients { get; set; } = [];
    public ICollection<RecipeIngredient> RecipeIngredients { get; set; } = [];
}
