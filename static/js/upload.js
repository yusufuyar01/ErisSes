(function () {
  var form = document.querySelector(".upload-form");
  if (!form || !window.FormData) {
    return;
  }
  var input = form.querySelector('input[type="file"]');
  var zone = form.querySelector(".dropzone");
  var status = document.getElementById("upload-status");
  var button = form.querySelector('button[type="submit"]');
  if (zone && input) {
    ["dragenter", "dragover"].forEach(function (name) {
      zone.addEventListener(name, function (event) {
        event.preventDefault();
        zone.classList.add("is-dragover");
      });
    });
    ["dragleave", "drop"].forEach(function (name) {
      zone.addEventListener(name, function (event) {
        event.preventDefault();
        zone.classList.remove("is-dragover");
      });
    });
    function fileSize(bytes) {
      if (bytes < 1024) {
        return bytes + " B";
      }
      if (bytes < 1024 * 1024) {
        return Math.round(bytes / 1024) + " KB";
      }
      return (bytes / (1024 * 1024)).toFixed(1) + " MB";
    }
    function showFileName() {
      var slot = zone.querySelector("[data-file-name]");
      var help = zone.querySelector(".help");
      var preview = zone.querySelector("[data-file-preview]");
      if (!slot) {
        return;
      }
      var file = input.files && input.files[0];
      if (!file) {
        zone.classList.remove("has-file");
        slot.textContent = "Dosyayı seçin veya bu alana bırakın.";
        if (help) {
          help.textContent = help.getAttribute("data-idle-help") || help.textContent;
        }
        if (preview) {
          preview.hidden = true;
          preview.removeAttribute("src");
        }
        return;
      }
      zone.classList.add("has-file");
      slot.textContent = file.name;
      if (help) {
        help.textContent = fileSize(file.size) + ". Değiştirmek için yeniden seçin.";
      }
      if (!preview) {
        return;
      }
      if (file.type.indexOf("image/") === 0) {
        var reader = new FileReader();
        reader.onload = function () {
          preview.src = reader.result;
          preview.hidden = false;
        };
        reader.readAsDataURL(file);
      } else {
        preview.hidden = true;
        preview.removeAttribute("src");
      }
    }
    zone.addEventListener("drop", function (event) {
      if (!event.dataTransfer || !event.dataTransfer.files.length) {
        return;
      }
      input.files = event.dataTransfer.files;
      showFileName();
    });
    input.addEventListener("change", showFileName);
  }
  form.addEventListener("submit", function () {
    window.setTimeout(function () {
      if (button) {
        button.disabled = true;
      }
      if (status) {
        status.textContent = "Belge işleniyor, lütfen bekleyin.";
      }
    }, 0);
  });
})();
