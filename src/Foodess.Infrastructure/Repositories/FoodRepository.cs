using Foodess.Core.Entities;
using Foodess.Core.Interfaces;
using Foodess.Infrastructure.Data;
using Microsoft.EntityFrameworkCore;

namespace Foodess.Infrastructure.Repositories;

public class FoodRepository : IFoodRepository
{
    private readonly FoodessDbContext _db;

    public FoodRepository(FoodessDbContext db) => _db = db;

    public async Task<Food?> GetByIdAsync(int id)
    {
        return await _db.Foods
            .Include(f => f.FoodGroup)
            .FirstOrDefaultAsync(f => f.Id == id);
    }

    public async Task<IReadOnlyList<Food>> SearchAsync(string query, int limit = 20)
    {
        var pattern = $"%{query}%";
        return await _db.Foods
            .Include(f => f.FoodGroup)
            .Where(f => EF.Functions.Like(f.Name, pattern) ||
                        (f.NameEn != null && EF.Functions.Like(f.NameEn, pattern)))
            .OrderBy(f => f.Name)
            .Take(limit)
            .ToListAsync();
    }

    public async Task<IReadOnlyList<FoodNutrient>> GetNutrientsAsync(int foodId)
    {
        return await _db.FoodNutrients
            .Include(fn => fn.Nutrient)
            .Where(fn => fn.FoodId == foodId)
            .OrderBy(fn => fn.Nutrient.SortOrder)
            .ThenBy(fn => fn.Nutrient.Name)
            .ToListAsync();
    }
}
