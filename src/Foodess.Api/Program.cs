using Foodess.Core.Interfaces;
using Foodess.Infrastructure;
using Foodess.Infrastructure.Data;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

var connectionString = builder.Configuration.GetConnectionString("DefaultConnection")
    ?? "Data Source=foodess.db";

builder.Services.AddFoodessInfrastructure(connectionString);
builder.Services.AddOpenApi();

var app = builder.Build();

// Ensure DB is created
using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<FoodessDbContext>();
    db.Database.EnsureCreated();
}

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
}

// Food endpoints
app.MapGet("/api/foods/search", async (string query, IFoodRepository repo, int limit = 20) =>
    Results.Ok(await repo.SearchAsync(query, limit)))
    .WithName("SearchFoods");

app.MapGet("/api/foods/{id}", async (int id, IFoodRepository repo) =>
    await repo.GetByIdAsync(id) is { } food
        ? Results.Ok(food)
        : Results.NotFound())
    .WithName("GetFood");

app.MapGet("/api/foods/{id}/nutrients", async (int id, IFoodRepository repo) =>
    Results.Ok(await repo.GetNutrientsAsync(id)))
    .WithName("GetFoodNutrients");

// Recipe endpoints
app.MapGet("/api/recipes", async (IRecipeRepository repo) =>
    Results.Ok(await repo.ListAllAsync()))
    .WithName("ListRecipes");

app.MapGet("/api/recipes/{id}", async (int id, IRecipeRepository repo) =>
    await repo.GetByIdAsync(id) is { } recipe
        ? Results.Ok(recipe)
        : Results.NotFound())
    .WithName("GetRecipe");

app.MapGet("/api/recipes/{id}/nutrition", async (int id, INutritionCalculator calc) =>
    Results.Ok(await calc.CalculateRecipeNutritionAsync(id)))
    .WithName("GetRecipeNutrition");

app.Run();
