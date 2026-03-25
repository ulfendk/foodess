namespace Foodess.Core.Entities;

public class FoodGroup
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;

    public ICollection<Food> Foods { get; set; } = [];
}
