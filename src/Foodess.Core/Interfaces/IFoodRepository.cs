using Foodess.Core.Entities;

namespace Foodess.Core.Interfaces;

public interface IFoodRepository
{
    Task<Food?> GetByIdAsync(int id);
    Task<IReadOnlyList<Food>> SearchAsync(string query, int limit = 20);
    Task<IReadOnlyList<FoodNutrient>> GetNutrientsAsync(int foodId);
}
