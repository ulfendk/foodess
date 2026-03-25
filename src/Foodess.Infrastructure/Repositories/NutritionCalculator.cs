using Foodess.Core.DTOs;
using Foodess.Core.Interfaces;
using Foodess.Infrastructure.Data;
using Microsoft.EntityFrameworkCore;

namespace Foodess.Infrastructure.Repositories;

public class NutritionCalculator : INutritionCalculator
{
    private readonly FoodessDbContext _db;

    public NutritionCalculator(FoodessDbContext db) => _db = db;

    public async Task<RecipeNutritionDto> CalculateRecipeNutritionAsync(int recipeId)
    {
        var recipe = await _db.Recipes
            .Include(r => r.Ingredients)
            .FirstOrDefaultAsync(r => r.Id == recipeId)
            ?? throw new ArgumentException($"Recipe {recipeId} not found");

        if (recipe.Ingredients.Count == 0)
        {
            return new RecipeNutritionDto(
                recipe.Id, recipe.Name, recipe.Servings,
                0, 0, []);
        }

        var totalWeight = recipe.Ingredients.Sum(i => i.AmountGrams);
        var nutrientTotals = new Dictionary<int, double>();

        foreach (var ingredient in recipe.Ingredients)
        {
            var scale = ingredient.AmountGrams / 100.0;
            var foodNutrients = await _db.FoodNutrients
                .Where(fn => fn.FoodId == ingredient.FoodId && fn.Value != null)
                .ToListAsync();

            foreach (var fn in foodNutrients)
            {
                var nid = fn.NutrientId;
                if (!nutrientTotals.ContainsKey(nid))
                    nutrientTotals[nid] = 0;
                nutrientTotals[nid] += fn.Value!.Value * scale;
            }
        }

        var nutrientIds = nutrientTotals.Keys.ToList();
        var nutrients = await _db.Nutrients
            .Where(n => nutrientIds.Contains(n.Id))
            .OrderBy(n => n.SortOrder)
            .ThenBy(n => n.Name)
            .ToListAsync();

        var values = nutrients.Select(n => new NutrientValueDto(
            n.Id, n.Name, n.NameEn, n.Unit,
            Math.Round(nutrientTotals[n.Id], 4),
            Math.Round(nutrientTotals[n.Id] / recipe.Servings, 4)
        )).ToList();

        return new RecipeNutritionDto(
            recipe.Id, recipe.Name, recipe.Servings,
            totalWeight, totalWeight / recipe.Servings, values);
    }

    public async Task<IReadOnlyList<NutrientValueDto>> CalculateFoodNutritionAsync(int foodId, double amountGrams)
    {
        var scale = amountGrams / 100.0;

        var foodNutrients = await _db.FoodNutrients
            .Include(fn => fn.Nutrient)
            .Where(fn => fn.FoodId == foodId && fn.Value != null)
            .OrderBy(fn => fn.Nutrient.SortOrder)
            .ThenBy(fn => fn.Nutrient.Name)
            .ToListAsync();

        return foodNutrients.Select(fn => new NutrientValueDto(
            fn.NutrientId,
            fn.Nutrient.Name,
            fn.Nutrient.NameEn,
            fn.Nutrient.Unit,
            Math.Round(fn.Value!.Value * scale, 4),
            Math.Round(fn.Value.Value * scale, 4)
        )).ToList();
    }
}
