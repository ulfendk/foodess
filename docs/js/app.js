/**
 * Foodess – frontend application logic.
 * Loads pre-generated foods.json and renders food search + recipe views.
 */

/* ── State ──────────────────────────────────────────────────────────── */
let db = { foods: [], recipes: [], meta: {} };
let selectedFoodId = null;

/* ── Bootstrap ──────────────────────────────────────────────────────── */
document.addEventListener("DOMContentLoaded", () => {
  loadData();
  setupTabs();
  document.getElementById("search-input").addEventListener("input", onSearchInput);
  document.getElementById("search-btn").addEventListener("click", onSearchBtn);
  document.getElementById("search-input").addEventListener("keydown", e => {
    if (e.key === "Enter") onSearchBtn();
  });
  document.getElementById("amount-input").addEventListener("input", onAmountChange);
});

/* ── Data loading ───────────────────────────────────────────────────── */
async function loadData() {
  try {
    const resp = await fetch("data/foods.json");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    db = await resp.json();
    renderFoodList(db.foods);
    renderRecipes(db.recipes);
  } catch (err) {
    showLoadError(err.message);
  }
}

function showLoadError(msg) {
  ["food-list", "recipe-list"].forEach(id => {
    document.getElementById(id).innerHTML =
      `<div class="empty-state"><div class="icon">⚠️</div><p>Could not load data: ${msg}</p></div>`;
  });
}

/* ── Tab switching ──────────────────────────────────────────────────── */
function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });
}

/* ── Food search ────────────────────────────────────────────────────── */
function onSearchInput() { /* live filter */ renderFoodList(filteredFoods()); }
function onSearchBtn()   { renderFoodList(filteredFoods()); }

function filteredFoods() {
  const q = (document.getElementById("search-input").value || "").toLowerCase().trim();
  if (!q) return db.foods;
  return db.foods.filter(f =>
    f.name.toLowerCase().includes(q) ||
    (f.name_en && f.name_en.toLowerCase().includes(q)) ||
    (f.food_group && f.food_group.toLowerCase().includes(q))
  );
}

function renderFoodList(foods) {
  const list = document.getElementById("food-list");
  if (!foods.length) {
    list.innerHTML = `<div class="empty-state"><div class="icon">🔍</div>
      <p>No foods found. Try a different search term.</p></div>`;
    return;
  }
  list.innerHTML = foods.map(f => `
    <div class="food-card${f.id === selectedFoodId ? " selected" : ""}"
         data-id="${f.id}" onclick="selectFood(${f.id})">
      <div class="food-name">${escHtml(f.name)}</div>
      <div class="food-name-en">${escHtml(f.name_en || "")}</div>
      <span class="food-group-badge">${escHtml(f.food_group || "")}</span>
    </div>
  `).join("");
}

function selectFood(foodId) {
  selectedFoodId = foodId;
  renderFoodList(filteredFoods());
  const food = db.foods.find(f => f.id === foodId);
  if (!food) return;
  showNutrientPanel(food, parseFloat(document.getElementById("amount-input").value) || 100);
}

function onAmountChange() {
  if (selectedFoodId === null) return;
  const food = db.foods.find(f => f.id === selectedFoodId);
  if (food) showNutrientPanel(food, parseFloat(document.getElementById("amount-input").value) || 100);
}

function showNutrientPanel(food, amountG) {
  const panel = document.getElementById("nutrient-panel");
  panel.classList.remove("hidden");

  document.getElementById("panel-title").textContent = food.name;
  document.getElementById("panel-subtitle").textContent =
    food.name_en ? `${food.name_en} · ${food.food_group}` : food.food_group;

  const scale = amountG / 100;
  const macroKeys = ["Energi, kcal", "Energi, kJ", "Protein", "Fedt", "Kulhydrat", "Kostfibre", "Sukker", "Salt"];
  const isMacro = n => macroKeys.includes(n.name);

  const rows = food.nutrients_per_100g.map(n => {
    const val = (n.value * scale).toFixed(n.unit === "kJ" || n.unit === "kcal" ? 0 : 2);
    return `<tr class="${isMacro(n) ? "macro" : ""}">
      <td>${escHtml(n.name)}</td>
      <td>${escHtml(n.name_en || "")}</td>
      <td>${val}</td>
      <td>${escHtml(n.unit)}</td>
    </tr>`;
  }).join("");

  document.getElementById("nutrient-tbody").innerHTML = rows;
}

/* ── Recipes ────────────────────────────────────────────────────────── */
function renderRecipes(recipes) {
  const list = document.getElementById("recipe-list");
  if (!recipes || !recipes.length) {
    list.innerHTML = `<div class="empty-state"><div class="icon">🍽️</div>
      <p>No recipes available.</p></div>`;
    return;
  }

  list.innerHTML = recipes.map(r => {
    const macro = extractMacros(r.nutrition_per_serving);
    return `
    <div class="recipe-card">
      <header>
        <h2>${escHtml(r.name)}</h2>
        <div class="meta">${r.servings} serving${r.servings !== 1 ? "s" : ""}
          · ${r.total_weight_g.toFixed(0)} g total
          · ${r.weight_per_serving_g.toFixed(0)} g / serving
          ${r.description ? `<br>${escHtml(r.description)}` : ""}
        </div>
      </header>

      <div class="macro-grid">
        ${macroTile(macro.energy_kcal, "kcal")}
        ${macroTile(macro.protein_g, "Protein")}
        ${macroTile(macro.fat_g, "Fat")}
        ${macroTile(macro.carb_g, "Carbs")}
        ${macro.fibre_g != null ? macroTile(macro.fibre_g, "Fibre") : ""}
        ${macro.salt_g != null ? macroTile(macro.salt_g, "Salt") : ""}
      </div>

      <details>
        <summary>Show ingredients &amp; full nutrition</summary>

        <ul class="ingredients-list">
          ${r.ingredients.map(i => `
            <li>
              <span>${escHtml(i.food_name)}${i.note ? ` <span class="text-muted">(${escHtml(i.note)})</span>` : ""}</span>
              <span class="ing-amount">${i.amount_g} g</span>
            </li>
          `).join("")}
        </ul>

        <table class="nutrient-table">
          <thead>
            <tr>
              <th>Nutrient (DA)</th>
              <th>Nutrient (EN)</th>
              <th>Per serving</th>
              <th>Unit</th>
            </tr>
          </thead>
          <tbody>
            ${r.nutrition_per_serving.map(n => {
              const macroNames = ["Energi, kcal","Energi, kJ","Protein","Fedt","Kulhydrat","Kostfibre","Sukker","Salt"];
              const hi = macroNames.includes(n.name) ? " class=\"macro\"" : "";
              return `<tr${hi}><td>${escHtml(n.name)}</td><td>${escHtml(n.name_en||"")}</td>
                <td style="text-align:right;font-weight:500">${n.value_per_serving.toFixed(2)}</td>
                <td style="text-align:right;color:var(--clr-muted)">${escHtml(n.unit)}</td></tr>`;
            }).join("")}
          </tbody>
        </table>
      </details>
    </div>
    `;
  }).join("");
}

function extractMacros(nutrients) {
  const find = (...names) => {
    for (const nm of names) {
      const n = nutrients.find(x => x.name === nm || x.name_en === nm);
      if (n) return n.value_per_serving;
    }
    return null;
  };
  return {
    energy_kcal: find("Energi, kcal", "Energy, kcal"),
    protein_g:   find("Protein"),
    fat_g:       find("Fedt", "Fat"),
    carb_g:      find("Kulhydrat", "Carbohydrate"),
    fibre_g:     find("Kostfibre", "Dietary fibre"),
    salt_g:      find("Salt"),
  };
}

function macroTile(value, label) {
  if (value === null) return "";
  const display = value < 10 ? value.toFixed(1) : value.toFixed(0);
  return `<div class="macro-tile">
    <div class="value">${display}</div>
    <div class="label">${escHtml(label)}</div>
  </div>`;
}

/* ── Utilities ──────────────────────────────────────────────────────── */
function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
