// Form Wizard Logic
let currentStep = 1;
const totalSteps = 3;

function updateStepIndicator() {
  // Update step numbers
  document.querySelectorAll(".step").forEach((step) => {
    const stepNum = parseInt(step.dataset.step);
    if (stepNum === currentStep) {
      step.classList.add("active");
    } else {
      step.classList.remove("active");
    }
  });

  // Show/hide steps
  document.querySelectorAll(".wizard-step").forEach((step) => {
    const stepId = step.id;
    const stepNum = parseInt(stepId.replace("step", ""));

    if (stepNum === currentStep) {
      step.classList.add("active");
    } else {
      step.classList.remove("active");
    }
  });

  // Update buttons
  if (currentStep === 1) {
    document.getElementById("prevBtn").style.display = "none";
    document.getElementById("nextBtn").style.display = "inline-block";
    document.getElementById("submitBtn").style.display = "none";
    document.getElementById("nextBtn").innerHTML =
      'Selanjutnya <i class="bi bi-chevron-right"></i>';
  } else if (currentStep === totalSteps) {
    document.getElementById("prevBtn").style.display = "inline-block";
    document.getElementById("nextBtn").style.display = "none";
    document.getElementById("submitBtn").style.display = "inline-block";
    updateReview(); // Update review data
  } else {
    document.getElementById("prevBtn").style.display = "inline-block";
    document.getElementById("nextBtn").style.display = "inline-block";
    document.getElementById("submitBtn").style.display = "none";
    document.getElementById("nextBtn").innerHTML =
      'Selanjutnya <i class="bi bi-chevron-right"></i>';
  }
}

function validateStep(step) {
  if (step === 1) {
    // Validate basic info
    const name = document.getElementById("name").value.trim();
    const location = document.getElementById("location").value.trim();
    const price = document.getElementById("price").value.trim();

    if (!name) {
      Swal.fire({
        icon: "warning",
        title: "Nama Kosong",
        text: "Nama property harus diisi",
        confirmButtonColor: "#3085d6",
      });
      document.getElementById("name").focus();
      return false;
    }

    if (!location) {
      Swal.fire({
        icon: "warning",
        title: "Lokasi Kosong",
        text: "Lokasi property harus diisi",
        confirmButtonColor: "#3085d6",
      });
      document.getElementById("location").focus();
      return false;
    }

    if (!price || isNaN(parseFloat(price))) {
      Swal.fire({
        icon: "warning",
        title: "Harga Tidak Valid",
        text: "Harga harus berupa angka yang valid",
        confirmButtonColor: "#3085d6",
      });
      document.getElementById("price").focus();
      return false;
    }

    // Validate price is reasonable
    const priceNum = parseFloat(price);
    if (priceNum < 100000) {
      Swal.fire({
        icon: "warning",
        title: "Harga Terlalu Rendah",
        text: "Harga property minimal Rp 100.000",
        confirmButtonColor: "#3085d6",
      });
      return false;
    }
  }

  return true;
}

function updateReview() {
  // Basic info
  document.getElementById("review-name").textContent =
    document.getElementById("name").value || "-";

  document.getElementById("review-location").textContent =
    document.getElementById("location").value || "-";

  const price = document.getElementById("price").value;
  if (price) {
    const formattedPrice = new Intl.NumberFormat("id-ID", {
      style: "currency",
      currency: "IDR",
      minimumFractionDigits: 0,
    }).format(price);
    document.getElementById("review-price").textContent = formattedPrice;
  } else {
    document.getElementById("review-price").textContent = "-";
  }

  document.getElementById("review-description").textContent =
    document.getElementById("description").value || "-";

  const photos = document.getElementById("photos").value;
  document.getElementById("review-photos").textContent = photos
    ? photos.substring(0, 50) + (photos.length > 50 ? "..." : "")
    : "-";

  // Attributes
  const attributeContainer = document.getElementById("review-attributes");
  attributeContainer.innerHTML = "";

  // Get all dynamic attribute inputs
  const attributeInputs = document.querySelectorAll('[name^="attr_"]');
  let hasAttributes = false;

  attributeInputs.forEach((input) => {
    const attrName = input.name.replace("attr_", "");
    let value = "";

    if (input.type === "checkbox") {
      value = input.checked ? "Ya" : "Tidak";
    } else if (input.type === "range") {
      value = input.value;
    } else if (input.tagName === "SELECT") {
      value = input.value || "";
    } else {
      value = input.value || "";
    }

    if (value && value !== "Tidak" && value !== "") {
      hasAttributes = true;
      const div = document.createElement("div");
      div.className = "mb-2";
      // Find display name from label
      const label = input.closest(".mb-3").querySelector(".form-label");
      const displayName = label ? label.textContent : attrName;

      div.innerHTML = `
          <div class="d-flex justify-content-between">
            <span><strong>${displayName}:</strong></span>
            <span class="badge bg-info">${value}</span>
          </div>`;
      attributeContainer.appendChild(div);
    }
  });

  if (!hasAttributes) {
    attributeContainer.innerHTML =
      '<div class="alert alert-light"><i class="bi bi-info-circle"></i> Tidak ada atribut yang dipilih</div>';
  }
}

function updateRangeValue(slider, attrName) {
  document.getElementById(`rangeValue_${attrName}`).textContent = slider.value;
}

// Event Listeners
document.getElementById("prevBtn").addEventListener("click", function () {
  if (currentStep > 1) {
    currentStep--;
    updateStepIndicator();
    // Haptic feedback
    if (window.navigator.vibrate) {
      window.navigator.vibrate(30);
    }
  }
});

document.getElementById("nextBtn").addEventListener("click", function () {
  if (validateStep(currentStep)) {
    if (currentStep < totalSteps) {
      currentStep++;
      updateStepIndicator();
      // Haptic feedback
      if (window.navigator.vibrate) {
        window.navigator.vibrate(30);
      }
    }
  }
});

// Enter key to go next
document.addEventListener("keydown", function (e) {
  if (e.key === "Enter" && currentStep < totalSteps) {
    if (validateStep(currentStep)) {
      currentStep++;
      updateStepIndicator();
    }
  }
});

// Auto-save form data to localStorage (prevent data loss)
function autoSaveForm() {
  const formData = {
    name: document.getElementById("name")?.value || "",
    location: document.getElementById("location")?.value || "",
    price: document.getElementById("price")?.value || "",
    description: document.getElementById("description")?.value || "",
    photos: document.getElementById("photos")?.value || "",
    step: currentStep,
  };

  // Save dynamic attributes
  const attributeInputs = document.querySelectorAll('[name^="attr_"]');
  attributeInputs.forEach((input) => {
    if (input.type === "checkbox") {
      formData[input.name] = input.checked;
    } else {
      formData[input.name] = input.value;
    }
  });

  localStorage.setItem("propertyDraft", JSON.stringify(formData));
}

// Load draft if exists
function loadDraft() {
  const draft = localStorage.getItem("propertyDraft");
  if (draft) {
    const data = JSON.parse(draft);

    // Ask user if they want to restore draft
    Swal.fire({
      title: "Draft Ditemukan",
      text: "Ada draft property yang belum disimpan. Mau dilanjutkan?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Ya, Lanjutkan",
      cancelButtonText: "Tidak, Mulai Baru",
    }).then((result) => {
      if (result.isConfirmed) {
        // Restore basic fields
        document.getElementById("name").value = data.name || "";
        document.getElementById("location").value = data.location || "";
        document.getElementById("price").value = data.price || "";
        document.getElementById("description").value = data.description || "";
        document.getElementById("photos").value = data.photos || "";

        // Restore dynamic attributes
        Object.keys(data).forEach((key) => {
          if (key.startsWith("attr_")) {
            const input = document.querySelector(`[name="${key}"]`);
            if (input) {
              if (input.type === "checkbox") {
                input.checked = data[key];
              } else {
                input.value = data[key];
              }
            }
          }
        });

        // Go to saved step
        if (data.step && data.step > 1) {
          currentStep = data.step;
          updateStepIndicator();
        }
      } else {
        // Clear draft
        localStorage.removeItem("propertyDraft");
      }
    });
  }
}

// Auto-save every 10 seconds
setInterval(autoSaveForm, 10000);

// Clear draft when form is successfully submitted
document.getElementById("propertyForm").addEventListener("submit", function () {
  localStorage.removeItem("propertyDraft");
});

// Initialize
document.addEventListener("DOMContentLoaded", function () {
  updateStepIndicator();
  loadDraft();

  // Add auto-save on input change
  document
    .querySelectorAll(
      "#propertyForm input, #propertyForm select, #propertyForm textarea"
    )
    .forEach((input) => {
      input.addEventListener("input", autoSaveForm);
      input.addEventListener("change", autoSaveForm);
    });
});
