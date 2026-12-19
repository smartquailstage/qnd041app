(function () {
    function toggleActaFieldset() {
      const tipoSelect = document.getElementById("id_tipo_documento");
      if (!tipoSelect) return;
  
      const esActa = tipoSelect.value === "acta";
      document
        .querySelectorAll(".documento-normativo-fieldset-acta")
        .forEach((el) => {
          el.style.display = esActa ? "" : "none";
        });
    }
  
    document.addEventListener("DOMContentLoaded", function () {
      const tipoSelect = document.getElementById("id_tipo_documento");
      if (!tipoSelect) return;
      toggleActaFieldset();
      tipoSelect.addEventListener("change", toggleActaFieldset);
    });
  })();
  