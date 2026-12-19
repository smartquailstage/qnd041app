(function () {
    function toggleComunicadoFieldsets() {
      const tipoSelect = document.getElementById("id_tipo");
      if (!tipoSelect) return;
  
      const esGeneral = tipoSelect.value === "general";
      const generalBlocks = document.querySelectorAll(".comunicado-fieldset-general");
      const particularBlocks = document.querySelectorAll(".comunicado-fieldset-particular");
  
      generalBlocks.forEach((el) => {
        el.style.display = esGeneral ? "" : "none";
      });
      particularBlocks.forEach((el) => {
        el.style.display = esGeneral ? "none" : "";
      });
    }
  
    document.addEventListener("DOMContentLoaded", function () {
      const tipoSelect = document.getElementById("id_tipo");
      if (!tipoSelect) return;
  
      toggleComunicadoFieldsets();
      tipoSelect.addEventListener("change", toggleComunicadoFieldsets);
    });
  })();

  