namespace Foodess.Core.DTOs;

public record RecipeNutritionDto(
    int RecipeId,
    string RecipeName,
    double Servings,
    double TotalWeightGrams,
    double WeightPerServingGrams,
    IReadOnlyList<NutrientValueDto> Nutrients
)
{
    public NutritionSummaryDto GetSummary() => new(
        Nutrients.FirstOrDefault(n => n.Name.Contains("Energi", StringComparison.OrdinalIgnoreCase) && n.Unit.Contains("kJ"))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Energi", StringComparison.OrdinalIgnoreCase) && n.Unit.Contains("kcal"))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Protein", StringComparison.OrdinalIgnoreCase))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Fedt", StringComparison.OrdinalIgnoreCase) || n.Name.Contains("Fat", StringComparison.OrdinalIgnoreCase))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Kulhydrat", StringComparison.OrdinalIgnoreCase) || n.Name.Contains("Carbohydrate", StringComparison.OrdinalIgnoreCase))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Kostfibre", StringComparison.OrdinalIgnoreCase) || n.Name.Contains("Fibre", StringComparison.OrdinalIgnoreCase))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Sukker", StringComparison.OrdinalIgnoreCase) || n.Name.Contains("Sugar", StringComparison.OrdinalIgnoreCase))?.ValuePerServing,
        Nutrients.FirstOrDefault(n => n.Name.Contains("Salt", StringComparison.OrdinalIgnoreCase))?.ValuePerServing
    );
}

public record NutritionSummaryDto(
    double? EnergyKJ,
    double? EnergyKcal,
    double? ProteinGrams,
    double? FatGrams,
    double? CarbohydrateGrams,
    double? DietaryFibreGrams,
    double? SugarGrams,
    double? SaltGrams
);
