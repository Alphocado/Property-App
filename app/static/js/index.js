function quickSearch() {
  const query = document.getElementById("quickSearch").value;
  if (query.trim()) {
    window.location.href = `/search?q=${encodeURIComponent(query)}`;
  }
}

// Enter key untuk search
document
  .getElementById("quickSearch")
  .addEventListener("keypress", function (e) {
    if (e.key === "Enter") {
      quickSearch();
    }
  });
