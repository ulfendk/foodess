# Project Context

- **Owner:** Regin Nielsen
- **Project:** foodess — web-based recipe database with detailed nutritional data from frida.fooddata.dk
- **Stack:** .NET 10 / C#, ASP.NET Core, Entity Framework Core, Blazor (or Razor Pages), SQL database
- **Created:** 2026-03-25T13:49:55Z

## Context from Mal (Architect)

**2026-03-25:** Mal scaffolded .NET 10 solution with six-layer architecture:
- **Solution:** Foodess.Core (domain), Foodess.Infrastructure (EF Core + SQLite), Foodess.Api (REST), Foodess.Web (Blazor Server frontend), Foodess.DataImport (console importer), Foodess.Tests (xUnit)
- **Database:** SQLite + EF Core (mirrors Python CLI, single file, zero deployment friction)
- **Frontend:** Blazor Server (best for data-heavy CRUD, avoids WASM bloat with ~1000 foods × 150 nutrients)
- **Import:** Console tool for FRIDA Excel (simpler than background service, mirrors Python CLI pattern)
- **Testing:** xUnit + FluentAssertions (idiomatic .NET 10, first-class async support)

**Your role:** Implement Blazor Server frontend in Foodess.Web layer. Domain model in Foodess.Core, repositories in Foodess.Infrastructure. See decisions.md for full context.

## Learnings

<!-- Append new learnings below. Each entry is something lasting about the project. -->
