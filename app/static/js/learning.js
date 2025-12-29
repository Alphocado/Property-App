function refreshStats() {
  fetch("/api/learning/stats")
    .then((response) => response.json())
    .then((data) => {
      location.reload();
    });
}

function runLearningCycle() {
  // Ini akan trigger secara otomatis, tapi bisa manual
  alert("Learning cycle runs automatically every 5 minutes");
}

function resetLearning(keepPatterns = false) {
  if (confirm("Are you sure you want to reset learning data?")) {
    const url = `/api/learning/reset?keep_patterns=${keepPatterns}`;
    fetch(url, { method: "POST" })
      .then((response) => response.json())
      .then((data) => {
        if (data.success) {
          alert("Learning data reset successfully");
          location.reload();
        } else {
          alert("Error: " + data.error);
        }
      });
  }
}
