function toggleOptionsField() {
  const inputType = document.getElementById("inputTypeSelect").value;
  const optionsField = document.getElementById("optionsField");

  if (inputType === "select") {
    optionsField.style.display = "block";
  } else {
    optionsField.style.display = "none";
  }
}

function editAttribute(id) {
  window.location.href = `/attribute-types/${id}/edit`;
}

// Update confirmDeleteAttribute:
function confirmDeleteAttribute(id, name) {
  Swal.fire({
    title: "Hapus Filter?",
    text: `Filter "${name}" akan dihapus dari semua properti. Lanjutkan?`,
    icon: "warning",
    showCancelButton: true,
    confirmButtonColor: "#d33",
    cancelButtonColor: "#3085d6",
    confirmButtonText: "Ya, Hapus!",
    cancelButtonText: "Batal",
  }).then((result) => {
    if (result.isConfirmed) {
      window.location.href = `/attribute-types/${id}/delete`;
    }
  });
}

// Initialize modal
document.addEventListener("DOMContentLoaded", function () {
  toggleOptionsField();
});
