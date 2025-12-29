document.addEventListener("DOMContentLoaded", function () {
  const searchForm = document.getElementById("searchForm");
  const hiddenFiltersContainer = document.getElementById(
    "hiddenFiltersContainer"
  );
  const activeFiltersBadge = document.getElementById("activeFiltersBadge");
  const filterLoading = document.getElementById("filterLoading");
  const filterContainer = document.getElementById("filterContainer");
  const applyFiltersBtn = document.getElementById("applyFiltersBtn");
  const resetFiltersBtn = document.getElementById("resetFiltersBtn");

  let currentFilters = {};

  // Load filters from API
  function loadFilters() {
    fetch("/api/search/filters")
      .then((response) => response.json())
      .then((data) => {
        if (data.success) {
          filterLoading.style.display = "none";
          filterContainer.style.display = "block";
          renderFilters(data.filters);
        }
      })
      .catch((error) => {
        console.error("Error loading filters:", error);
        filterLoading.innerHTML =
          '<div class="text-danger">Error loading filters</div>';
      });
  }

  // Render filters to the container
  function renderFilters(filterCategories) {
    let html = "";

    filterCategories.forEach((category) => {
      html += `
          <div class="filter-category mb-3">
            <h6 class="filter-category-title">
              <i class="bi ${category.icon}"></i> ${category.name}
            </h6>
            <div class="filter-items">
        `;

      category.filters.forEach((filter) => {
        html += renderFilterInput(filter);
      });

      html += `
            </div>
          </div>
        `;
    });

    filterContainer.innerHTML = html;

    // Add event listeners to filter inputs
    attachFilterListeners();
  }

  // Render individual filter input
  function renderFilterInput(filter) {
    const filterId = `filter_${filter.name}`;

    switch (filter.type) {
      case "select":
        let optionsHtml = '<option value="">Pilih...</option>';
        filter.options.forEach((option) => {
          optionsHtml += `<option value="${option}">${option}</option>`;
        });

        return `
            <div class="mb-2">
              <label class="form-label small mb-1">${filter.display_name}</label>
              <select class="form-select form-select-sm filter-input" 
                      data-filter-name="${filter.name}" 
                      id="${filterId}">
                ${optionsHtml}
              </select>
            </div>
          `;

      case "checkbox":
        return `
            <div class="form-check mb-2">
              <input class="form-check-input filter-input" 
                     type="checkbox" 
                     data-filter-name="${filter.name}" 
                     id="${filterId}"
                     value="true">
              <label class="form-check-label small" for="${filterId}">
                ${filter.display_name}
              </label>
            </div>
          `;

      case "range":
        return `
            <div class="mb-2">
              <label class="form-label small mb-1">
                ${filter.display_name} 
                <span id="${filterId}_value" class="badge bg-secondary float-end">${filter.min}</span>
              </label>
              <input type="range" 
                     class="form-range filter-input" 
                     data-filter-name="${filter.name}" 
                     id="${filterId}"
                     min="${filter.min}" 
                     max="${filter.max}" 
                     step="${filter.step || 1}"
                     value="${filter.min}">
            </div>
          `;

      case "text":
      case "number":
        return `
            <div class="mb-2">
              <label class="form-label small mb-1">${filter.display_name}</label>
              <input type="${filter.type}" 
                     class="form-control form-control-sm filter-input" 
                     data-filter-name="${filter.name}" 
                     id="${filterId}"
                     placeholder="Masukkan nilai...">
            </div>
          `;

      default:
        return "";
    }
  }

  // Attach event listeners to filter inputs
  function attachFilterListeners() {
    // Select change
    document.querySelectorAll(".filter-input").forEach((input) => {
      input.addEventListener("change", function () {
        updateFilterValue(this);
      });

      // For range inputs, update value display on input
      if (input.type === "range") {
        input.addEventListener("input", function () {
          const valueDisplay = document.getElementById(`${this.id}_value`);
          if (valueDisplay) {
            valueDisplay.textContent = this.value;
          }
        });
      }
    });
  }

  // Update filter value in currentFilters object
  function updateFilterValue(input) {
    const filterName = input.dataset.filterName;
    let value = "";

    if (input.type === "checkbox") {
      value = input.checked ? "true" : "";
    } else if (input.type === "select-one" && input.value === "") {
      value = "";
    } else {
      value = input.value.trim();
    }

    if (value) {
      currentFilters[filterName] = value;
    } else {
      delete currentFilters[filterName];
    }

    updateActiveFiltersBadge();
  }

  // Update active filters badge
  function updateActiveFiltersBadge() {
    const filterCount = Object.keys(currentFilters).length;

    if (filterCount > 0) {
      activeFiltersBadge.style.display = "flex";

      let badgesHtml = '<span class="badge bg-info me-1">Filter Aktif:</span>';

      Object.entries(currentFilters).forEach(([name, value]) => {
        badgesHtml += `
            <span class="badge bg-primary">
              ${name}: ${value}
              <button type="button" class="btn-close btn-close-white ms-1" 
                      style="font-size: 0.6rem;"
                      data-filter-name="${name}"></button>
            </span>
          `;
      });

      badgesHtml += `
          <span class="badge bg-secondary">
            ${filterCount} filter
          </span>
        `;

      activeFiltersBadge.innerHTML = badgesHtml;

      // Add event listeners to remove buttons
      activeFiltersBadge.querySelectorAll(".btn-close").forEach((btn) => {
        btn.addEventListener("click", function () {
          const filterName = this.dataset.filterName;
          removeFilter(filterName);
        });
      });
    } else {
      activeFiltersBadge.style.display = "none";
    }
  }

  // Remove a filter
  function removeFilter(filterName) {
    delete currentFilters[filterName];

    // Reset the corresponding input
    const input = document.querySelector(`[data-filter-name="${filterName}"]`);
    if (input) {
      if (input.type === "checkbox") {
        input.checked = false;
      } else if (input.type === "select-one") {
        input.value = "";
      } else {
        input.value = "";
      }
    }

    updateActiveFiltersBadge();
  }

  // Apply filters to search form
  function applyFilters() {
    // Clear existing hidden inputs
    hiddenFiltersContainer.innerHTML = "";

    // Add hidden inputs for each filter
    Object.entries(currentFilters).forEach(([name, value]) => {
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = `filter_${name}`;
      input.value = value;
      hiddenFiltersContainer.appendChild(input);
    });

    // Update URL for sharing
    updateURL();
  }

  // Update browser URL without reloading
  function updateURL() {
    const params = new URLSearchParams();

    // Add search query if exists
    const searchInput = document.getElementById("mainSearchInput");
    if (searchInput.value.trim()) {
      params.set("q", searchInput.value.trim());
    }

    // Add filters
    Object.entries(currentFilters).forEach(([name, value]) => {
      params.set(`filter_${name}`, value);
    });

    // Update browser URL (optional, doesn't reload page)
    const newUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState({}, "", newUrl);
  }

  // Reset all filters
  function resetFilters() {
    currentFilters = {};

    // Reset all filter inputs
    document.querySelectorAll(".filter-input").forEach((input) => {
      if (input.type === "checkbox") {
        input.checked = false;
      } else if (input.type === "select-one") {
        input.value = "";
      } else {
        input.value = "";

        // For range inputs, reset value display
        if (input.type === "range") {
          const valueDisplay = document.getElementById(`${input.id}_value`);
          if (valueDisplay) {
            valueDisplay.textContent = input.min;
          }
        }
      }
    });

    updateActiveFiltersBadge();
    hiddenFiltersContainer.innerHTML = "";
  }

  // Quick filter buttons
  document.querySelectorAll(".filter-quick").forEach((btn) => {
    btn.addEventListener("click", function () {
      const filterData = JSON.parse(this.dataset.filter);
      Object.assign(currentFilters, filterData);

      // Update UI and apply
      updateFilterUIFromCurrent();
      applyFilters();
      searchForm.submit();
    });
  });

  // Quick filter combo buttons
  document.querySelectorAll(".filter-quick-combo").forEach((btn) => {
    btn.addEventListener("click", function () {
      const filters = JSON.parse(this.dataset.filters);
      currentFilters = filters;

      // Update UI and apply
      updateFilterUIFromCurrent();
      applyFilters();
      searchForm.submit();
    });
  });

  // Update filter UI from currentFilters
  function updateFilterUIFromCurrent() {
    Object.entries(currentFilters).forEach(([name, value]) => {
      const input = document.querySelector(`[data-filter-name="${name}"]`);
      if (input) {
        if (input.type === "checkbox") {
          input.checked = value === "true";
        } else if (input.type === "select-one") {
          input.value = value;
        } else {
          input.value = value;

          // For range inputs, update value display
          if (input.type === "range") {
            const valueDisplay = document.getElementById(`${input.id}_value`);
            if (valueDisplay) {
              valueDisplay.textContent = value;
            }
          }
        }
      }
    });

    updateActiveFiltersBadge();
  }

  // Event listeners
  applyFiltersBtn.addEventListener("click", function () {
    applyFilters();
    searchForm.submit();
  });

  resetFiltersBtn.addEventListener("click", resetFilters);

  // Load filters on page load
  loadFilters();

  // Check for existing filters in URL
  function loadFiltersFromURL() {
    const urlParams = new URLSearchParams(window.location.search);

    // Load search query
    const query = urlParams.get("q");
    if (query) {
      document.getElementById("mainSearchInput").value = query;
    }

    // Load filters
    urlParams.forEach((value, key) => {
      if (key.startsWith("filter_")) {
        const filterName = key.substring(7); // Remove 'filter_' prefix
        currentFilters[filterName] = value;
      }
    });

    // Update UI after filters are loaded
    setTimeout(() => {
      updateFilterUIFromCurrent();
      applyFilters();
    }, 500);
  }

  // Load filters from URL on page load
  loadFiltersFromURL();

  // Mobile filter modal
  const filterModal = new bootstrap.Modal(
    document.getElementById("filterModal")
  );
  const filterModalBody = document.getElementById("filterModalBody");
  const applyMobileFiltersBtn = document.getElementById("applyMobileFilters");

  // Copy filters to modal for mobile
  function setupMobileFilters() {
    filterModalBody.innerHTML = filterContainer.innerHTML;
    attachFilterListeners();
  }

  // Show filter modal on mobile
  document
    .querySelector('[data-bs-target="#filterModal"]')
    ?.addEventListener("click", setupMobileFilters);

  applyMobileFiltersBtn.addEventListener("click", function () {
    applyFilters();
    searchForm.submit();
  });

  // Existing autocomplete code (keep as is)
  // ... [Your existing autocomplete code here]
});
