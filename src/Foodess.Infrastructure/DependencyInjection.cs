using Foodess.Core.Interfaces;
using Foodess.Infrastructure.Data;
using Foodess.Infrastructure.Repositories;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;

namespace Foodess.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddFoodessInfrastructure(
        this IServiceCollection services,
        string connectionString)
    {
        services.AddDbContext<FoodessDbContext>(options =>
            options.UseSqlite(connectionString));

        services.AddScoped<IFoodRepository, FoodRepository>();
        services.AddScoped<IRecipeRepository, RecipeRepository>();
        services.AddScoped<INutritionCalculator, NutritionCalculator>();

        return services;
    }
}
