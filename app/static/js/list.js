// Mobile swipe gestures untuk property cards
document.addEventListener("DOMContentLoaded", function () {
  const propertyCards = document.querySelectorAll(".property-card");
  let startX, startY, endX, endY;

  propertyCards.forEach((card) => {
    card.addEventListener(
      "touchstart",
      function (e) {
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
      },
      false
    );

    card.addEventListener(
      "touchend",
      function (e) {
        endX = e.changedTouches[0].clientX;
        endY = e.changedTouches[0].clientY;

        const diffX = startX - endX;
        const diffY = startY - endY;

        // Detect swipe left/right (for quick actions)
        if (Math.abs(diffX) > 50 && Math.abs(diffY) < 30) {
          if (diffX > 0) {
            // Swipe left - show delete option
            showQuickAction(this, "delete");
          } else {
            // Swipe right - show edit option
            showQuickAction(this, "edit");
          }
          e.preventDefault();
        }
      },
      false
    );

    // Prevent default card click during swipe
    card.addEventListener("click", function (e) {
      if (this.classList.contains("swiping")) {
        e.preventDefault();
        this.classList.remove("swiping");
      }
    });
  });

  function showQuickAction(card, action) {
    card.classList.add("swiping");

    // Simple visual feedback
    if (action === "delete") {
      card.style.transform = "translateX(-80px)";
      setTimeout(() => {
        card.style.transform = "";
        card.classList.remove("swiping");
      }, 1000);
    } else if (action === "edit") {
      card.style.transform = "translateX(80px)";
      setTimeout(() => {
        card.style.transform = "";
        card.classList.remove("swiping");
      }, 1000);
    }
  }
});
