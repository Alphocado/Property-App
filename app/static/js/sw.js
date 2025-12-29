// Service Worker untuk Property AI Makassar
// Version: 1.0 - Basic Offline Capability

const CACHE_VERSION = "1.0.2";
const CACHE_NAME = `property-ai-cache-${CACHE_VERSION}`;
const OFFLINE_PAGE = "/offline.html";

// Assets to cache for offline use
const STATIC_ASSETS = [
  "/",
  "/static/css/main.css",
  "/static/js/main.js",
  "/static/css/bootstrap.min.css",
  "/static/css/bootstrap-icons.css",
  "/static/js/bootstrap.bundle.min.js",
  "/static/css/bootstrap-4.css",
  "/static/js/axios.min.js",
  "/static/js/sweetalert2.min.js",
];

// API endpoints yang ingin kita cache (data yang sering diakses)
const API_CACHE_ENDPOINTS = ["/api/properties", "/api/attribute-types"];

// Precache halaman penting saat install
const CRITICAL_PAGES = ["/", "/properties", "/search", "/attribute-types"];

// Batasi ukuran cache
const MAX_CACHE_SIZE = 50 * 1024 * 1024; // 50MB

async function enforceCacheSizeLimit() {
  const cache = await caches.open(CACHE_NAME);
  const keys = await cache.keys();

  let totalSize = 0;
  const entries = [];

  for (const request of keys) {
    const response = await cache.match(request);
    if (response) {
      const size = (await response.blob()).size;
      totalSize += size;
      entries.push({ request, size, timestamp: Date.now() });
    }
  }

  // Sort by timestamp (oldest first)
  entries.sort((a, b) => a.timestamp - b.timestamp);

  // Remove oldest entries if over limit
  while (totalSize > MAX_CACHE_SIZE && entries.length > 0) {
    const entry = entries.shift();
    await cache.delete(entry.request);
    totalSize -= entry.size;
  }
}

// Install Service Worker
self.addEventListener("install", (event) => {
  console.log("[Service Worker] Installing...");

  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => {
        console.log("[Service Worker] Caching static assets");
        return cache.addAll(STATIC_ASSETS);
      })
      .then(() => {
        console.log("[Service Worker] Installation complete");
        return self.skipWaiting();
      })
      .catch((error) => {
        console.error("[Service Worker] Installation failed:", error);
      })
  );
});

// Activate Service Worker
self.addEventListener("activate", (event) => {
  console.log("[Service Worker] Activating...");

  // Clean up old caches
  event.waitUntil(
    caches
      .keys()
      .then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => {
            if (cacheName !== CACHE_NAME) {
              console.log("[Service Worker] Deleting old cache:", cacheName);
              return caches.delete(cacheName);
            }
          })
        );
      })
      .then(() => {
        console.log("[Service Worker] Activation complete");
        return self.clients.claim();
      })
  );
});

// Fetch Strategy: Cache First, then Network
self.addEventListener("fetch", (event) => {
  // Skip non-GET requests
  if (event.request.method !== "GET") return;

  const requestUrl = new URL(event.request.url);

  // Skip Chrome extensions and external domains (except CDNs we cache)
  if (
    requestUrl.origin !== self.location.origin &&
    !requestUrl.href.includes("cdn.jsdelivr.net") &&
    !requestUrl.href.includes("unpkg.com")
  ) {
    return;
  }

  // Special handling for API calls
  if (requestUrl.pathname.startsWith("/api/")) {
    handleApiRequest(event);
    return;
  }

  // For HTML pages, use Network First, then Cache
  if (event.request.headers.get("accept").includes("text/html")) {
    handleHtmlRequest(event);
    return;
  }

  // For static assets, use Cache First
  handleStaticAssetRequest(event);
});

// Handle HTML pages (Network First)
function handleHtmlRequest(event) {
  event.respondWith(
    fetch(event.request)
      .then((response) => {
        // Check if we received a valid response
        if (!response || response.status !== 200 || response.type !== "basic") {
          return response;
        }

        // Clone the response
        const responseToCache = response.clone();

        // Cache the page
        caches.open(CACHE_NAME).then((cache) => {
          cache.put(event.request, responseToCache);
        });

        return response;
      })
      .catch(() => {
        // Network failed, try cache
        return caches.match(event.request).then((cachedResponse) => {
          if (cachedResponse) {
            return cachedResponse;
          }

          // If not in cache, show offline page
          return caches.match(OFFLINE_PAGE).then((offlinePage) => {
            return (
              offlinePage ||
              new Response("Offline - Tidak ada koneksi internet")
            );
          });
        });
      })
  );
}

// Handle API requests (Cache First, Update in Background)
function handleApiRequest(event) {
  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      // Return cached response immediately
      const fetchPromise = fetch(event.request)
        .then((networkResponse) => {
          // Update cache with fresh response
          if (networkResponse.ok) {
            const clone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(event.request, clone);
            });
          }
          return networkResponse;
        })
        .catch(() => {
          // Network failed, do nothing (we already have cached response)
        });

      // Return cached response if available, otherwise wait for network
      return cachedResponse || fetchPromise;
    })
  );
}

// Handle static assets (Cache First)
function handleStaticAssetRequest(event) {
  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      if (cachedResponse) {
        // Update cache in background
        fetch(event.request)
          .then((response) => {
            if (response.ok) {
              const clone = response.clone();
              caches.open(CACHE_NAME).then((cache) => {
                cache.put(event.request, clone);
              });
            }
          })
          .catch(() => {
            // Silently fail, we already have cached version
          });

        return cachedResponse;
      }

      // Not in cache, fetch from network
      return fetch(event.request)
        .then((response) => {
          // Cache the response for future
          if (response.ok) {
            const clone = response.clone();
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(event.request, clone);
            });
          }
          return response;
        })
        .catch((error) => {
          console.error("[Service Worker] Fetch failed:", error);
          return new Response("Network error", { status: 503 });
        });
    })
  );
}

// Background Sync for offline data submission
self.addEventListener("sync", (event) => {
  console.log("[Service Worker] Background sync:", event.tag);

  if (event.tag === "sync-new-properties") {
    event.waitUntil(syncNewProperties());
  }
});

// Sync new properties when online
async function syncNewProperties() {
  console.log("[Service Worker] Syncing new properties...");

  // Get pending properties from IndexedDB or localStorage
  // This is a placeholder - you'd implement actual sync logic here
  const pendingProperties = await getPendingProperties();

  for (const property of pendingProperties) {
    try {
      await syncProperty(property);
      await removePendingProperty(property.id);
    } catch (error) {
      console.error("[Service Worker] Sync failed:", error);
    }
  }
}

// Placeholder functions for background sync
async function getPendingProperties() {
  // In a real app, you'd use IndexedDB
  return [];
}

async function syncProperty(property) {
  // Sync a single property to server
  return fetch("/api/properties", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(property),
  });
}

async function removePendingProperty(id) {
  // Remove from pending queue
  return Promise.resolve();
}

// Push notifications (optional)
self.addEventListener("push", (event) => {
  console.log("[Service Worker] Push received:", event);

  const title = "Property AI Makassar";
  const options = {
    body: "Ada property baru yang sesuai dengan kriteria Anda!",
    icon: "/static/icon.png",
    badge: "/static/badge.png",
  };

  event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener("notificationclick", (event) => {
  console.log("[Service Worker] Notification clicked");
  event.notification.close();

  event.waitUntil(clients.openWindow("/"));
});

// Periodic sync for updates (requires permission)
self.addEventListener("periodicsync", (event) => {
  if (event.tag === "update-properties") {
    console.log("[Service Worker] Periodic sync for properties");
    event.waitUntil(updateCachedProperties());
  }
});

async function updateCachedProperties() {
  // Update cached properties data
  try {
    const response = await fetch("/api/properties");
    if (response.ok) {
      const data = await response.json();

      // Store in cache
      const cache = await caches.open(CACHE_NAME);
      await cache.put("/api/properties", new Response(JSON.stringify(data)));

      console.log("[Service Worker] Properties cache updated");
    }
  } catch (error) {
    console.error("[Service Worker] Periodic sync failed:", error);
  }
}

// Handle message from main thread
self.addEventListener("message", (event) => {
  console.log("[Service Worker] Message received:", event.data);

  if (event.data.type === "SKIP_WAITING") {
    self.skipWaiting();
  }

  if (event.data.type === "UPDATE_CACHE") {
    updateCache();
  }
});

async function updateCache() {
  console.log("[Service Worker] Updating cache...");

  const cache = await caches.open(CACHE_NAME);
  const requests = await cache.keys();

  for (const request of requests) {
    try {
      const networkResponse = await fetch(request);
      if (networkResponse.ok) {
        await cache.put(request, networkResponse);
      }
    } catch (error) {
      console.log(`[Service Worker] Failed to update: ${request.url}`);
    }
  }

  // Send message back to client
  self.clients.matchAll().then((clients) => {
    clients.forEach((client) => {
      client.postMessage({
        type: "CACHE_UPDATED",
        timestamp: new Date().toISOString(),
      });
    });
  });
}
