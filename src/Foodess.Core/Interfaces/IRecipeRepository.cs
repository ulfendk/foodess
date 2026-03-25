using Foodess.Core.Entities;

namespace Foodess.Core.Interfaces;

public interface IRecipeRepository
{
    Task<Recipe?> GetByIdAsync(int id);
    Task<IReadOnlyList<Recipe>> ListAllAsync();
    Task<Recipe> CreateAsync(Recipe recipe);
    Task UpdateAsync(Recipe recipe);
    Task DeleteAsync(int id);
    Task<RecipeIngredient> AddIngredientAsync(int recipeId, RecipeIngredient ingredient);
    Task UpdateIngredientAsync(RecipeIngredient ingredient);
    Task RemoveIngredientAsync(int ingredientId);
}
