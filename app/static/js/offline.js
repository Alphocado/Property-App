document.addEventListener("DOMContentLoaded", function () {
  // Load cached data
  loadCachedData();

  // Retry connection button
  document.getElementById("retryButton").addEventListener("click", function () {
    if (navigator.onLine) {
      window.location.href = "/";
    } else {
      alert("Masih offline. Periksa koneksi internet Anda.");
    }
  });

  // Close button
  document.getElementById("closeButton").addEventListener("click", function () {
    history.back();
  });

  // Check connection status periodically
  setInterval(() => {
    if (navigator.onLine) {
      window.location.href = "/";
    }
  }, 5000);
});

async function loadCachedData() {
  const container = document.getElementById("cachedData");

  try {
    // Try to get cached data from service worker
    const cache = await caches.open("property-ai-cache-v1");
    const cachedUrls = await cache.keys();

    const htmlPages = cachedUrls.filter(
      (req) =>
        req.url.includes(window.location.origin) &&
        req.headers.get("accept")?.includes("text/html")
    );

    if (htmlPages.length > 0) {
      container.innerHTML = `
                        <h6>Halaman yang tersedia offline:</h6>
                        ${htmlPages
                          .map(
                            (req, index) => `
                            <div class="cached-item">
                                <span>Halaman ${index + 1}</span>
                                <button class="btn btn-sm btn-outline-primary" onclick="window.location='${
                                  req.url
                                }'">
                                    Buka
                                </button>
                            </div>
                        `
                          )
                          .join("")}
                    `;
    } else {
      container.innerHTML = `
                        <div class="alert alert-warning">
                            <i class="bi bi-exclamation-triangle"></i>
                            Tidak ada data yang tersedia offline.
                        </div>
                    `;
    }
  } catch (error) {
    console.error("Error loading cached data:", error);
    container.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="bi bi-x-circle"></i>
                        Gagal memuat data offline.
                    </div>
                `;
  }
}
