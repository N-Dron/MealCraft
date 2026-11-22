function addIngredientRow() {
  const container = document.getElementById('ingredients-container');
  const template = document.getElementById('ingredient-row-template');
  if (!container || !template) return;
  container.appendChild(template.content.cloneNode(true));
}
function removeIngredientRow(btn) {
  const container = document.getElementById('ingredients-container');
  if (!container) return;
  if (container.querySelectorAll('.ing-row').length <= 1) {
    alert('В рецепте должен быть указан хотя бы один ингредиент.');
    return;
  }
  btn.closest('.ing-row').remove();
}
function copyShoppingList() {
  const rows = document.querySelectorAll('.shop-item:not(.checked)');
  if (!rows.length) { alert('Все продукты уже отмечены как купленные!'); return; }
  const lines = Array.from(rows).map(el => `- ${el.dataset.name || ''}: ${el.dataset.qty || ''}`);
  const text = 'Список покупок MealCraft:\n' + lines.join('\n');
  if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => alert('Список покупок скопирован!'));
  else prompt('Скопируйте список покупок:', text);
}
