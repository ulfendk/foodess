# Squad Decisions

## ADR: .NET 10 Solution Architecture

**Date:** 2026-03-25  
**Status:** Accepted  
**Author:** Mal (Lead/Architect)

### Context

The project currently has a working Python CLI with SQLite backend, FRIDA Excel import, and recipe/nutrition management. The user wants to build a **web-based recipe database** in **.NET 10 / C#** with detailed nutritional data from frida.fooddata.dk.

### Decision

#### Solution Structure

```
src/
├── Foodess.sln
├── Foodess.Core/            # Domain entities, interfaces, DTOs (no dependencies)
├── Foodess.Infrastructure/  # EF Core DbContext, repositories, data access
├── Foodess.Api/             # REST API with minimal endpoints
├── Foodess.Web/             # Blazor Server web app
├── Foodess.DataImport/      # Console tool for FRIDA Excel import
└── Foodess.Tests/           # xUnit test project
```

**Dependency graph:**
- Core → (none)
- Infrastructure → Core
- Api, Web, DataImport, Tests → Core, Infrastructure

#### Database: SQLite via EF Core

**Why SQLite:**
- Same database engine as Python CLI — data can be shared/migrated easily
- Zero deployment friction — single file, no server
- EF Core's SQLite provider is mature and production-ready
- For a recipe database, SQLite's performance is more than adequate

**If production-ready scaling is needed later:** Swap to PostgreSQL — EF Core makes this a config change.

#### Frontend: Blazor Server

**Why Blazor Server over Blazor WASM or Razor Pages:**
- **Blazor Server** has the best DX for data-heavy CRUD apps — no API serialization, direct service injection
- Real-time UI updates work naturally for recipe editing
- SEO is handled (server-rendered HTML)
- No WASM download penalty
- Danish food data (~1000 foods × 150 nutrients) would bloat WASM payload
- Razor Pages would work but lacks interactive component model

#### FRIDA Import: Console Tool (Foodess.DataImport)

**Why console tool over background service:**
- FRIDA data updates ~yearly — doesn't need always-on ingestion
- Console tool can be run manually or via cron/scheduled task
- Simpler deployment — no hosted service to manage
- Python import logic was already CLI-based; this mirrors that pattern

### Domain Model (from Python analysis)

| Entity | Description |
|--------|-------------|
| FoodGroup | Categories (Dairy, Meat, etc.) |
| Food | Individual food items with Danish/English names |
| Nutrient | Parameters like Protein, Fat, Energy with units |
| FoodNutrient | Value per 100g for each food × nutrient |
| Recipe | User-created recipes with servings count |
| RecipeIngredient | Food + amount in grams + optional note |
| FridaImportLog | Audit trail for imports |

### Consequences

- Python CLI remains in place — both can share the same SQLite database
- EF Core migrations should be used for schema changes going forward
- Web app runs on Kestrel; consider nginx reverse proxy for production
- OpenAPI available at `/openapi/v1.json` for API consumers

### Alternatives Considered

| Option | Rejected Because |
|--------|------------------|
| PostgreSQL | Overkill for local/small-scale recipe app; SQLite is simpler |
| Blazor WASM | Large payload for nutrition data; no advantage for CRUD app |
| Razor Pages | Works, but less interactive; Blazor is the modern choice |
| Background service for import | FRIDA updates rarely; CLI is simpler |

---

## Decision: xUnit as Test Framework

**From:** Jayne (QA)  
**Date:** 2026-03-25  
**Status:** Accepted

### Chosen Framework

**xUnit + FluentAssertions** for all .NET test code.

### Rationale

xUnit is idiomatic for .NET 10, has first-class async support, and integrates cleanly with `WebApplicationFactory` for integration tests. FluentAssertions improves assertion readability and failure messages.

### Key Test Categories

1. **Unit tests** (`Foodess.Core.Tests`) — nutrition calculator, recipe service, ingredient validation. No I/O.
2. **Integration tests** (`Foodess.Api.Tests`) — full HTTP stack via `WebApplicationFactory`, in-memory DB.
3. **Data/import tests** (`Foodess.Data.Tests`) — FRIDA Excel import pipeline, edge cases, idempotency.

### Edge Cases to Prioritize

In priority order:

1. `null` nutrient value in FRIDA row → must not throw NullReferenceException in calculator
2. `0` nutrient value → must not be treated as missing/null
3. Missing nutrient row entirely → nutrient absent from result, not zero
4. Fractional servings (e.g. 2.5) → floating-point within tolerance ±0.001
5. Nutrient unit field preservation → kJ vs kcal must not be confused
6. Duplicate FRIDA import (replace=true / replace=false) → row counts stable
7. API: unknown recipe ID → 404 (not 500)
8. API: empty recipe nutrition → 200 with empty nutrients list (not 404)

### Test Data Strategy

- **Builders** for unit and integration tests (fluent C# builder pattern)
- **Synthetic fixtures** (generated `.xlsx`) for import tests — no hand-maintained files
- **Real FRIDA subset** (≤10 foods) committed under `tests/fixtures/` for smoke tests only

### Future Decisions

- FRIDA Excel library choice: `ClosedXML` vs `EPPlus` — pending team discussion

---

## Governance

- All meaningful changes require team consensus
- Document architectural decisions here
- Keep history focused on work, decisions focused on direction
