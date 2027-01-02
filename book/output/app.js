document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("toc-filter");
  const items = document.querySelectorAll(".toc-list li");
  if (!input) return;
  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    items.forEach((li) => {
      li.style.display = li.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  });
});
