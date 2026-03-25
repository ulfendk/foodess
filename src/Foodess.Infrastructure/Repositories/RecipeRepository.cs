using Foodess.Core.Entities;
using Foodess.Core.Interfaces;
using Foodess.Infrastructure.Data;
using Microsoft.EntityFrameworkCore;

namespace Foodess.Infrastructure.Repositories;

public class RecipeRepository : IRecipeRepository
{
    private readonly FoodessDbContext _db;

    public RecipeRepository(FoodessDbContext db) => _db = db;

    public async Task<Recipe?> GetByIdAsync(int id)
    {
        return await _db.Recipes
            .Include(r => r.Ingredients)
                .ThenInclude(i => i.Food)
                    .ThenInclude(f => f.FoodGroup)
            .FirstOrDefaultAsync(r => r.Id == id);
    }

    public async Task<IReadOnlyList<Recipe>> ListAllAsync()
    {
        return await _db.Recipes
            .OrderBy(r => r.Name)
            .ToListAsync();
    }

    public async Task<Recipe> CreateAsync(Recipe recipe)
    {
        _db.Recipes.Add(recipe);
        await _db.SaveChangesAsync();
        return recipe;
    }

    public async Task UpdateAsync(Recipe recipe)
    {
        _db.Recipes.Update(recipe);
        await _db.SaveChangesAsync();
    }

    public async Task DeleteAsync(int id)
    {
        var recipe = await _db.Recipes.FindAsync(id);
        if (recipe != null)
        {
            _db.Recipes.Remove(recipe);
            await _db.SaveChangesAsync();
        }
    }

    public async Task<RecipeIngredient> AddIngredientAsync(int recipeId, RecipeIngredient ingredient)
    {
        ingredient.RecipeId = recipeId;
        _db.RecipeIngredients.Add(ingredient);
        await _db.SaveChangesAsync();
        return ingredient;
    }

    public async Task UpdateIngredientAsync(RecipeIngredient ingredient)
    {
        _db.RecipeIngredients.Update(ingredient);
        await _db.SaveChangesAsync();
    }

    public async Task RemoveIngredientAsync(int ingredientId)
    {
        var ingredient = await _db.RecipeIngredients.FindAsync(ingredientId);
        if (ingredient != null)
        {
            _db.RecipeIngredients.Remove(ingredient);
            await _db.SaveChangesAsync();
        }
    }
}
