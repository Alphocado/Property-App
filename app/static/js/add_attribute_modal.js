document.addEventListener("DOMContentLoaded", function () {
  const quickAttributeForm = document.getElementById("quickAttributeForm");

  if (quickAttributeForm) {
    quickAttributeForm.addEventListener("submit", function (e) {
      const displayNameInput = this.querySelector('input[name="display_name"]');
      const nameInput = this.querySelector('input[name="name"]');

      // Generate name from display_name (lowercase, replace spaces with underscores)
      const name = displayNameInput.value
        .toLowerCase()
        .replace(/[^\w\s]/gi, "")
        .replace(/\s+/g, "_");

      nameInput.value = name;
    });
  }
});
