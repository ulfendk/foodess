namespace Foodess.Core.Entities;

public class RecipeIngredient
{
    public int Id { get; set; }
    public int RecipeId { get; set; }
    public int FoodId { get; set; }
    public double AmountGrams { get; set; }
    public string? Note { get; set; }

    public Recipe Recipe { get; set; } = null!;
    public Food Food { get; set; } = null!;
}
