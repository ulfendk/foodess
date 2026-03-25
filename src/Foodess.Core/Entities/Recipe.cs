namespace Foodess.Core.Entities;

public class Recipe
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string? Description { get; set; }
    public double Servings { get; set; } = 1;

    public ICollection<RecipeIngredient> Ingredients { get; set; } = [];
}
