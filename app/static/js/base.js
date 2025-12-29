// ============================================
// MOBILE TOUCH ENHANCEMENTS & HAPTIC FEEDBACK
// ============================================

// Check if device supports haptic feedback
const supportsHaptic = "vibrate" in navigator;
const isMobile =
  /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
    navigator.userAgent
  );

// Enhanced haptic feedback
function hapticFeedback(type = "light") {
  if (!supportsHaptic) return;

  const patterns = {
    light: [50],
    medium: [100],
    heavy: [150],
    success: [100, 50, 100],
    warning: [200, 100, 200],
    error: [300, 100, 300, 100, 300],
  };

  navigator.vibrate(patterns[type] || [50]);
}

// Touch ripple effect
function createRipple(event) {
  const button = event.currentTarget;
  const circle = document.createElement("span");
  const diameter = Math.max(button.clientWidth, button.clientHeight);
  const radius = diameter / 2;

  circle.style.width = circle.style.height = `${diameter}px`;
  circle.style.left = `${event.clientX - button.offsetLeft - radius}px`;
  circle.style.top = `${event.clientY - button.offsetTop - radius}px`;
  circle.classList.add("ripple");

  const ripple = button.getElementsByClassName("ripple")[0];
  if (ripple) ripple.remove();

  button.appendChild(circle);

  // Add haptic feedback
  hapticFeedback("light");
}

// Enhanced touch feedback for all interactive elements
function enhanceTouchElements() {
  // Add ripple effect to buttons
  const buttons = document.querySelectorAll(".btn:not(.no-ripple)");
  buttons.forEach((btn) => {
    btn.addEventListener("touchstart", createRipple);
    btn.addEventListener("mousedown", createRipple);
  });

  // Add active state on touch
  const touchElements = document.querySelectorAll(
    ".btn, .property-card, .nav-link, .dropdown-item, .list-group-item"
  );
  touchElements.forEach((el) => {
    el.addEventListener("touchstart", function () {
      this.classList.add("touch-active");
      hapticFeedback("light");
    });

    el.addEventListener("touchend", function () {
      this.classList.remove("touch-active");
    });

    el.addEventListener("touchcancel", function () {
      this.classList.remove("touch-active");
    });
  });

  // Prevent long-press context menu on mobile
  document.addEventListener("contextmenu", function (e) {
    if (isMobile) e.preventDefault();
  });

  // Double-tap to zoom prevention (for buttons)
  let lastTouchEnd = 0;
  document.addEventListener(
    "touchend",
    function (event) {
      const now = Date.now();
      if (now - lastTouchEnd <= 300) {
        event.preventDefault();
      }
      lastTouchEnd = now;
    },
    false
  );
}

// Confirm delete function with haptic feedback
function confirmDelete(id, name) {
  hapticFeedback("warning");

  Swal.fire({
    title: "Hapus Property?",
    html: `Apakah Anda yakin ingin menghapus <strong>"${name}"</strong>?`,
    icon: "warning",
    showCancelButton: true,
    confirmButtonColor: "#d33",
    cancelButtonColor: "#3085d6",
    confirmButtonText: "Ya, Hapus!",
    cancelButtonText: "Batal",
    allowOutsideClick: false,
    allowEscapeKey: false,
    backdrop: true,
  }).then((result) => {
    if (result.isConfirmed) {
      hapticFeedback("success");
      window.location.href = `/properties/${id}/delete`;
    } else {
      hapticFeedback("light");
    }
  });
}

// Format price with better display
function formatPrice(price, withCurrency = true) {
  if (!price && price !== 0) return "-";

  const formatter = new Intl.NumberFormat("id-ID", {
    style: withCurrency ? "currency" : "decimal",
    currency: "IDR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  });

  return withCurrency
    ? formatter.format(price)
    : formatter.format(price).replace(/,/g, ".");
}

// Auto-format price inputs
function initPriceFormatting() {
  const priceInputs = document.querySelectorAll(
    'input[name="price"], input[type="number"][data-price]'
  );

  priceInputs.forEach((input) => {
    // Format initial value
    if (input.value && !isNaN(input.value)) {
      const num = parseFloat(input.value);
      input.value = formatPrice(num, false);
    }

    // Format on input
    input.addEventListener("input", function (e) {
      let value = e.target.value.replace(/[^\d]/g, "");

      if (value) {
        const num = parseInt(value);
        e.target.value = formatPrice(num, false);
      }
    });

    // Convert back to number on submit
    const form = input.closest("form");
    if (form) {
      form.addEventListener("submit", function () {
        const rawValue = input.value.replace(/[^\d]/g, "");
        input.value = rawValue;
      });
    }

    // Add thousand separator on blur
    input.addEventListener("blur", function () {
      if (this.value && !isNaN(this.value.replace(/\./g, ""))) {
        const num = parseFloat(this.value.replace(/\./g, ""));
        this.value = formatPrice(num, false);
      }
    });
  });
}

// Swipe detection for mobile
function initSwipeGestures() {
  let startX, startY, endX, endY;
  const threshold = 50; // Minimum swipe distance
  const restraint = 100; // Maximum allowed vertical movement
  const allowedTime = 300; // Maximum swipe time

  const touchableElements = document.querySelectorAll(
    ".property-card, .swipeable"
  );

  touchableElements.forEach((element) => {
    let startTime;

    element.addEventListener("touchstart", function (e) {
      const touch = e.touches[0];
      startX = touch.clientX;
      startY = touch.clientY;
      startTime = Date.now();
      this.classList.add("swipe-start");
    });

    element.addEventListener("touchend", function (e) {
      const touch = e.changedTouches[0];
      endX = touch.clientX;
      endY = touch.clientY;
      const elapsedTime = Date.now() - startTime;

      // Check if it's a valid swipe
      if (elapsedTime <= allowedTime) {
        const distX = endX - startX;
        const distY = endY - startY;

        if (Math.abs(distX) >= threshold && Math.abs(distY) <= restraint) {
          if (distX > 0) {
            // Swipe right
            handleSwipeRight(this);
          } else {
            // Swipe left
            handleSwipeLeft(this);
          }
          e.preventDefault();
        }
      }

      this.classList.remove("swipe-start");
    });
  });

  function handleSwipeRight(element) {
    hapticFeedback("medium");
    element.classList.add("swipe-right");
    setTimeout(() => element.classList.remove("swipe-right"), 300);

    // Show quick edit option
    if (element.classList.contains("property-card")) {
      const editUrl = element.querySelector('a[href*="/edit"]');
      if (editUrl) {
        Swal.fire({
          title: "Edit Property?",
          icon: "question",
          showCancelButton: true,
          confirmButtonText: "Ya, Edit",
          cancelButtonText: "Batal",
        }).then((result) => {
          if (result.isConfirmed) {
            window.location.href = editUrl.href;
          }
        });
      }
    }
  }

  function handleSwipeLeft(element) {
    hapticFeedback("medium");
    element.classList.add("swipe-left");
    setTimeout(() => element.classList.remove("swipe-left"), 300);

    // Show quick delete option for property cards
    if (element.classList.contains("property-card")) {
      const propertyId =
        element.dataset.id ||
        element.querySelector("[data-property-id]")?.dataset.propertyId;
      const propertyName = element.querySelector(".card-title")?.textContent;

      if (propertyId && propertyName) {
        confirmDelete(propertyId, propertyName.trim());
      }
    }
  }
}

// Keyboard shortcuts for power users
function initKeyboardShortcuts() {
  document.addEventListener("keydown", function (e) {
    // Ctrl/Cmd + N: New property
    if ((e.ctrlKey || e.metaKey) && e.key === "n") {
      e.preventDefault();
      const newBtn = document.querySelector('a[href*="/properties/add"]');
      if (newBtn) newBtn.click();
    }

    // Ctrl/Cmd + F: Search focus
    if ((e.ctrlKey || e.metaKey) && e.key === "f") {
      e.preventDefault();
      const searchInput = document.querySelector(
        'input[type="search"], input[name="q"]'
      );
      if (searchInput) searchInput.focus();
    }

    // Escape: Close modals/alerts
    if (e.key === "Escape") {
      const modal = document.querySelector(".modal.show");
      if (modal) {
        const closeBtn = modal.querySelector(
          '.btn-close, [data-bs-dismiss="modal"]'
        );
        if (closeBtn) closeBtn.click();
      }

      const alerts = document.querySelectorAll(".alert-dismissible");
      alerts.forEach((alert) => {
        const closeBtn = alert.querySelector(".btn-close");
        if (closeBtn) closeBtn.click();
      });
    }
  });
}

// Show touch tutorial for first-time mobile users
function showTouchTutorial() {
  if (!isMobile) return;

  const hasSeenTutorial = localStorage.getItem("propertyAiTouchTutorial");
  if (hasSeenTutorial) return;

  setTimeout(() => {
    Swal.fire({
      title: "Tips Penggunaan Mobile",
      html: `
    <div class="text-start">
      <p><i class="bi bi-hand-index"></i> <strong>Swipe kanan/kiri</strong> pada property card untuk aksi cepat</p>
      <p><i class="bi bi-hand-index-fill"></i> <strong>Tekan lama</strong> untuk detail cepat</p>
      <p><i class="bi bi-arrow-left-right"></i> <strong>Geser</strong> filter untuk nilai range</p>
      <p><i class="bi bi-vibrate"></i> <strong>Haptic feedback</strong> aktif untuk konfirmasi</p>
    </div>
  `,
      icon: "info",
      confirmButtonText: "Mengerti",
      showCloseButton: true,
      allowOutsideClick: false,
    });

    localStorage.setItem("propertyAiTouchTutorial", "true");
  }, 2000);
}

// Initialize everything when DOM is loaded
document.addEventListener("DOMContentLoaded", function () {
  console.log("Initializing Mobile Touch Enhancements...");

  // Initialize all enhancements
  enhanceTouchElements();
  initPriceFormatting();
  initSwipeGestures();
  initKeyboardShortcuts();
  showTouchTutorial();

  // Add CSS classes for touch devices
  if (isMobile) {
    document.body.classList.add("is-mobile");
  }

  if (supportsHaptic) {
    document.body.classList.add("has-haptic");
  }

  // Service Worker Registration (keep existing)
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker
      .register("/static/js/sw.js")
      .then((registration) => {
        console.log("ServiceWorker registered:", registration.scope);
      })
      .catch((error) => {
        console.log("ServiceWorker registration failed:", error);
      });
  }

  // Online/Offline status (keep existing)
  updateOnlineStatus();
  window.addEventListener("online", updateOnlineStatus);
  window.addEventListener("offline", updateOnlineStatus);

  // Rest of existing service worker code...
  // [Keep all the existing service worker code from previous steps]
});

// Add touch-specific CSS dynamically
const touchStyles = `
.touch-active {
transform: scale(0.98) !important;
opacity: 0.9 !important;
}

.swipe-start {
transition: none !important;
}

.swipe-right {
animation: swipeRight 0.3s ease-out;
}

.swipe-left {
animation: swipeLeft 0.3s ease-out;
}

@keyframes swipeRight {
0% { transform: translateX(0); }
50% { transform: translateX(20px); }
100% { transform: translateX(0); }
}

@keyframes swipeLeft {
0% { transform: translateX(0); }
50% { transform: translateX(-20px); }
100% { transform: translateX(0); }
}

.ripple {
position: absolute;
border-radius: 50%;
background-color: rgba(255, 255, 255, 0.7);
transform: scale(0);
animation: ripple-animation 0.6s linear;
pointer-events: none;
}

@keyframes ripple-animation {
to {
  transform: scale(4);
  opacity: 0;
}
}

.btn {
position: relative;
overflow: hidden;
}

.property-card {
position: relative;
overflow: hidden;
}

/* Improve focus for touch */
@media (hover: none) {
.btn:hover {
  transform: none !important;
}

.property-card:hover {
  transform: none !important;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1) !important;
}
}

/* Long press effects */
.long-press {
animation: longPress 1.5s ease-out;
}

@keyframes longPress {
0% { transform: scale(1); }
50% { transform: scale(0.95); }
100% { transform: scale(1); }
}
`;

// Inject touch styles
const styleSheet = document.createElement("style");
styleSheet.textContent = touchStyles;
document.head.appendChild(styleSheet);

// Export utility functions for use in other scripts
window.PropertyAI = {
  hapticFeedback,
  formatPrice,
  confirmDelete,
  isMobile,
  supportsHaptic,
};
// ============================================
// Service Worker Registration
document.addEventListener("DOMContentLoaded", function () {
  // Check if service workers are supported
  if ("serviceWorker" in navigator) {
    console.log("Service Worker is supported");

    // Register service worker
    navigator.serviceWorker
      .register("/static/js/sw.js")
      .then((registration) => {
        console.log(
          "Service Worker registered with scope:",
          registration.scope
        );

        // Check for updates
        registration.addEventListener("updatefound", () => {
          const newWorker = registration.installing;
          console.log("Service Worker update found!");

          newWorker.addEventListener("statechange", () => {
            if (
              newWorker.state === "installed" &&
              navigator.serviceWorker.controller
            ) {
              // New content is available
              showUpdateNotification();
            }
          });
        });
      })
      .catch((error) => {
        console.error("Service Worker registration failed:", error);
      });

    // Listen for messages from service worker
    navigator.serviceWorker.addEventListener("message", (event) => {
      console.log("Message from Service Worker:", event.data);

      if (event.data.type === "CACHE_UPDATED") {
        showToast("Cache berhasil diperbarui", "success");
      }
    });
  } else {
    console.log("Service Worker not supported");
  }

  // Check online/offline status
  updateOnlineStatus();
  window.addEventListener("online", updateOnlineStatus);
  window.addEventListener("offline", updateOnlineStatus);

  // Background sync for form submissions
  if ("serviceWorker" in navigator && "SyncManager" in window) {
    // Request permission for background sync
    navigator.serviceWorker.ready
      .then((registration) => {
        return registration.sync.register("sync-new-properties");
      })
      .then(() => {
        console.log("Background sync registered");
      })
      .catch((error) => {
        console.log("Background sync failed:", error);
      });
  }

  // Initialize offline storage
  initOfflineStorage();
});

// Update online/offline status
function updateOnlineStatus() {
  const isOnline = navigator.onLine;
  const offlineIndicator = document.querySelector(".offline-indicator");

  if (offlineIndicator) {
    offlineIndicator.style.display = isOnline ? "none" : "block";
  }

  // Update UI based on online status
  document.body.classList.toggle("online", isOnline);
  document.body.classList.toggle("offline", !isOnline);

  // Enable/disable forms
  const forms = document.querySelectorAll("form");
  forms.forEach((form) => {
    const submitButton = form.querySelector('button[type="submit"]');
    if (submitButton) {
      if (!isOnline && form.hasAttribute("data-save-offline")) {
        submitButton.innerHTML = '<i class="bi bi-save"></i> Simpan Offline';
        submitButton.classList.remove("btn-primary");
        submitButton.classList.add("btn-warning");
      } else {
        submitButton.innerHTML = '<i class="bi bi-save"></i> Simpan';
        submitButton.classList.remove("btn-warning");
        submitButton.classList.add("btn-primary");
      }
    }
  });

  console.log("Online status:", isOnline ? "Online" : "Offline");
}

// Show update notification
function showUpdateNotification() {
  if (confirm("Versi baru tersedia! Muat ulang halaman untuk update?")) {
    window.location.reload();
  }
}

// Toast notification helper
function showToast(message, type = "info") {
  // Create toast element
  const toast = document.createElement("div");
  toast.className = `toast align-items-center text-bg-${type} border-0`;
  toast.setAttribute("role", "alert");
  toast.setAttribute("aria-live", "assertive");
  toast.setAttribute("aria-atomic", "true");

  toast.innerHTML = `
<div class="d-flex">
  <div class="toast-body">
    <i class="bi bi-info-circle me-2"></i> ${message}
  </div>
  <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
</div>`;

  // Add to container
  const container =
    document.getElementById("toastContainer") || createToastContainer();
  container.appendChild(toast);

  // Initialize and show
  const bsToast = new bootstrap.Toast(toast);
  bsToast.show();

  // Remove after hide
  toast.addEventListener("hidden.bs.toast", () => {
    toast.remove();
  });
}

function createToastContainer() {
  const container = document.createElement("div");
  container.id = "toastContainer";
  container.className = "toast-container position-fixed bottom-0 end-0 p-3";
  container.style.zIndex = "1100";
  document.body.appendChild(container);
  return container;
}

// Offline storage for form data
function initOfflineStorage() {
  if (!window.indexedDB) {
    console.log("IndexedDB not supported, using localStorage");
    return;
  }

  // Simple IndexedDB setup for offline data
  const request = indexedDB.open("PropertyAIOffline", 1);

  request.onerror = function (event) {
    console.error("IndexedDB error:", event.target.error);
  };

  request.onupgradeneeded = function (event) {
    const db = event.target.result;

    // Create object store for offline properties
    if (!db.objectStoreNames.contains("properties")) {
      const store = db.createObjectStore("properties", {
        keyPath: "id",
        autoIncrement: true,
      });
      store.createIndex("sync_status", "sync_status", { unique: false });
      store.createIndex("created_at", "created_at", { unique: false });
    }

    // Create object store for offline attribute types
    if (!db.objectStoreNames.contains("attributeTypes")) {
      db.createObjectStore("attributeTypes", { keyPath: "id" });
    }
  };

  request.onsuccess = function (event) {
    console.log("IndexedDB initialized");
  };
}

// Save form data for offline submission
function saveForOffline(formId, formData) {
  if (!navigator.onLine) {
    // Store in localStorage as fallback
    const offlineSubmissions = JSON.parse(
      localStorage.getItem("offlineSubmissions") || "[]"
    );
    offlineSubmissions.push({
      form: formId,
      data: formData,
      timestamp: new Date().toISOString(),
    });
    localStorage.setItem(
      "offlineSubmissions",
      JSON.stringify(offlineSubmissions)
    );

    showToast("Data disimpan offline dan akan dikirim saat online", "warning");
    return true;
  }
  return false;
}

// Sync offline data when back online
function syncOfflineData() {
  if (!navigator.onLine) return;

  const offlineSubmissions = JSON.parse(
    localStorage.getItem("offlineSubmissions") || "[]"
  );
  if (offlineSubmissions.length === 0) return;

  console.log(
    "Syncing offline data:",
    offlineSubmissions.length,
    "submissions"
  );

  // Process each submission
  offlineSubmissions.forEach((submission, index) => {
    // Send to server
    fetch("/api/sync-offline", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(submission),
    })
      .then((response) => {
        if (response.ok) {
          // Remove from queue
          offlineSubmissions.splice(index, 1);
          localStorage.setItem(
            "offlineSubmissions",
            JSON.stringify(offlineSubmissions)
          );
          showToast("Data offline berhasil disinkronisasi", "success");
        }
      })
      .catch((error) => {
        console.error("Sync failed:", error);
      });
  });
}

// Auto-sync when coming back online
window.addEventListener("online", syncOfflineData);
