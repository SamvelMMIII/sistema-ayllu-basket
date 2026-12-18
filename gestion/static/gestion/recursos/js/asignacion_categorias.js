document.addEventListener("DOMContentLoaded", function () {
  const seleccionarTodas = document.getElementById("id_todas_las_categorias");
  const categorias = document.querySelectorAll(
    '.category-checkbox-list input[name="categorias"]'
  );

  if (!seleccionarTodas || categorias.length === 0) {
    return;
  }

  seleccionarTodas.addEventListener("change", function () {
    categorias.forEach(function (categoria) {
      categoria.checked = seleccionarTodas.checked;
    });
  });

  categorias.forEach(function (categoria) {
    categoria.addEventListener("change", function () {
      seleccionarTodas.checked = Array.from(categorias).every(function (opcion) {
        return opcion.checked;
      });
    });
  });
});