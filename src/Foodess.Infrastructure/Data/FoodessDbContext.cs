using Foodess.Core.Entities;
using Microsoft.EntityFrameworkCore;

namespace Foodess.Infrastructure.Data;

public class FoodessDbContext : DbContext
{
    public FoodessDbContext(DbContextOptions<FoodessDbContext> options) : base(options) { }

    public DbSet<FoodGroup> FoodGroups => Set<FoodGroup>();
    public DbSet<Food> Foods => Set<Food>();
    public DbSet<Nutrient> Nutrients => Set<Nutrient>();
    public DbSet<FoodNutrient> FoodNutrients => Set<FoodNutrient>();
    public DbSet<Recipe> Recipes => Set<Recipe>();
    public DbSet<RecipeIngredient> RecipeIngredients => Set<RecipeIngredient>();
    public DbSet<FridaImportLog> FridaImportLogs => Set<FridaImportLog>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<FoodGroup>(entity =>
        {
            entity.ToTable("food_groups");
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Id).ValueGeneratedNever();
        });

        modelBuilder.Entity<Food>(entity =>
        {
            entity.ToTable("foods");
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Id).ValueGeneratedNever();
            entity.HasOne(e => e.FoodGroup)
                  .WithMany(g => g.Foods)
                  .HasForeignKey(e => e.FoodGroupId);
        });

        modelBuilder.Entity<Nutrient>(entity =>
        {
            entity.ToTable("nutrients");
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Id).ValueGeneratedNever();
        });

        modelBuilder.Entity<FoodNutrient>(entity =>
        {
            entity.ToTable("food_nutrients");
            entity.HasKey(e => new { e.FoodId, e.NutrientId });
            entity.HasOne(e => e.Food)
                  .WithMany(f => f.FoodNutrients)
                  .HasForeignKey(e => e.FoodId);
            entity.HasOne(e => e.Nutrient)
                  .WithMany(n => n.FoodNutrients)
                  .HasForeignKey(e => e.NutrientId);
        });

        modelBuilder.Entity<Recipe>(entity =>
        {
            entity.ToTable("recipes");
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Servings).HasDefaultValue(1);
        });

        modelBuilder.Entity<RecipeIngredient>(entity =>
        {
            entity.ToTable("recipe_ingredients");
            entity.HasKey(e => e.Id);
            entity.HasOne(e => e.Recipe)
                  .WithMany(r => r.Ingredients)
                  .HasForeignKey(e => e.RecipeId)
                  .OnDelete(DeleteBehavior.Cascade);
            entity.HasOne(e => e.Food)
                  .WithMany(f => f.RecipeIngredients)
                  .HasForeignKey(e => e.FoodId);
        });

        modelBuilder.Entity<FridaImportLog>(entity =>
        {
            entity.ToTable("frida_import_log");
            entity.HasKey(e => e.Id);
        });
    }
}
