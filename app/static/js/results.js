// Track ketika user mengklik properti dari hasil search
function trackSearchClick(query, propertyId) {
  if (!query) query = "";

  // Kirim request ke API (async, tidak blocking)
  fetch("/api/search/click", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      query: query,
      property_id: propertyId,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        console.log("Click tracked successfully");
      }
    })
    .catch((error) => console.error("Error tracking click:", error));

  // Biarkan link tetap bekerja
  return true;
}

// Juga track ketika halaman properti dibuka langsung dari search
document.addEventListener("DOMContentLoaded", function () {
  // Cek jika ada parameter referrer dari search
  const urlParams = new URLSearchParams(window.location.search);
  const fromSearch = urlParams.get("from_search");
  const searchQuery = urlParams.get("search_query");

  if (fromSearch === "true" && searchQuery) {
    const propertyIdMatch =
      window.location.pathname.match(/\/properties\/(\d+)/);
    if (propertyIdMatch) {
      const propertyId = parseInt(propertyIdMatch[1]);
      if (propertyId) {
        trackSearchClick(searchQuery, propertyId);
      }
    }
  }
});

// Range slider updates
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll('input[type="range"]').forEach((range) => {
    const filterName = range.name.replace("filter_", "");
    const valueDisplay = document.getElementById(`range_${filterName}_value`);
    if (valueDisplay) {
      range.addEventListener("input", function () {
        valueDisplay.textContent = this.value;
      });
    }
  });
});

// Form submission
document.addEventListener("DOMContentLoaded", function () {
  const filterForm = document.getElementById("filterForm");
  if (filterForm) {
    filterForm.addEventListener("submit", function (e) {
      // Remove empty filter values before submitting
      const inputs = this.querySelectorAll("input, select");
      inputs.forEach((input) => {
        if (
          (input.type === "text" || input.type === "number") &&
          !input.value.trim()
        ) {
          input.disabled = true;
        } else if (input.type === "select-one" && input.value === "") {
          input.disabled = true;
        } else if (input.type === "checkbox" && !input.checked) {
          input.disabled = true;
        }
      });
    });
  }
});
