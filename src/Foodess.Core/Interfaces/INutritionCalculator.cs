using Foodess.Core.DTOs;

namespace Foodess.Core.Interfaces;

public interface INutritionCalculator
{
    Task<RecipeNutritionDto> CalculateRecipeNutritionAsync(int recipeId);
    Task<IReadOnlyList<NutrientValueDto>> CalculateFoodNutritionAsync(int foodId, double amountGrams);
}
