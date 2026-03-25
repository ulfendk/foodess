namespace Foodess.Core.DTOs;

public record NutrientValueDto(
    int NutrientId,
    string Name,
    string? NameEn,
    string Unit,
    double ValueTotal,
    double ValuePerServing
);
