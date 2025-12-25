// ============================================
// CAMPUS HUB - Enhanced JavaScript
// Copy this entire file to: static/js/script.js
// ============================================

// DOM Ready Function
document.addEventListener("DOMContentLoaded", function () {
  console.log("🚀 Campus Hub loaded successfully");

  // Initialize all features
  initTooltips();
  initFormValidations();
  initAutoLogout();
  updateCurrentTime();
  initResponsiveTable();
  initSmoothScroll();
});

// ============ BOOTSTRAP COMPONENTS ============

function initTooltips() {
  try {
    const tooltipTriggerList = [].slice.call(
      document.querySelectorAll('[data-bs-toggle="tooltip"]')
    );
    tooltipTriggerList.map(function (tooltipTriggerEl) {
      return new bootstrap.Tooltip(tooltipTriggerEl);
    });
  } catch (error) {
    console.error("Tooltip initialization error:", error);
  }
}

// ============ FORM VALIDATION ============

function initFormValidations() {
  const forms = document.querySelectorAll("form");

  forms.forEach((form) => {
    form.addEventListener("submit", function (e) {
      const requiredFields = this.querySelectorAll("[required]");
      let isValid = true;

      requiredFields.forEach((field) => {
        if (!field.value.trim()) {
          showFieldError(field, "This field is required");
          isValid = false;
        } else {
          clearFieldError(field);
        }
      });

      // Password confirmation check
      const password = this.querySelector('[name="password"]');
      const confirmPassword = this.querySelector('[name="confirm_password"]');

      if (
        password &&
        confirmPassword &&
        password.value !== confirmPassword.value
      ) {
        showFieldError(confirmPassword, "Passwords do not match");
        isValid = false;
      }

      // Email validation
      const emailField = this.querySelector('[type="email"]');
      if (emailField && emailField.value) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(emailField.value)) {
          showFieldError(emailField, "Please enter a valid email address");
          isValid = false;
        }
      }

      if (!isValid) {
        e.preventDefault();
        showToast("Please fix the errors in the form", "danger");
      }
    });
  });
}

function showFieldError(field, message) {
  const errorDiv =
    field.parentNode.querySelector(".invalid-feedback") ||
    document.createElement("div");

  if (!errorDiv.classList.contains("invalid-feedback")) {
    errorDiv.className = "invalid-feedback";
    field.parentNode.appendChild(errorDiv);
  }

  errorDiv.textContent = message;
  field.classList.add("is-invalid");
}

function clearFieldError(field) {
  field.classList.remove("is-invalid");
  const errorDiv = field.parentNode.querySelector(".invalid-feedback");
  if (errorDiv) {
    errorDiv.remove();
  }
}

// ============ SESSION MANAGEMENT ============

function initAutoLogout() {
  let timeout;
  const INACTIVE_TIME = 25 * 60 * 1000; // 25 minutes
  const WARNING_TIME = 5 * 60 * 1000; // 5 minutes

  function resetTimer() {
    clearTimeout(timeout);
    timeout = setTimeout(logoutWarning, INACTIVE_TIME);
  }

  function logoutWarning() {
    if (
      confirm(
        "Your session will expire in 5 minutes due to inactivity. Do you want to stay logged in?"
      )
    ) {
      resetTimer();
      fetch("/api/user-info")
        .then((response) => response.json())
        .then((data) => {
          if (data.user_id) {
            showToast("Session extended", "success");
          }
        })
        .catch((error) => {
          console.error("Keep-alive error:", error);
        });
    } else {
      setTimeout(() => {
        window.location.href = "/logout";
      }, WARNING_TIME);
    }
  }

  // Reset timer on user activity
  const events = [
    "load",
    "mousemove",
    "keypress",
    "scroll",
    "click",
    "touchstart",
  ];
  events.forEach((event) => {
    window.addEventListener(event, resetTimer, { passive: true });
  });

  resetTimer();
}

// ============ NOTIFICATIONS ============

function showToast(message, type = "info") {
  let toastContainer = document.getElementById("toast-container");
  if (!toastContainer) {
    toastContainer = document.createElement("div");
    toastContainer.id = "toast-container";
    toastContainer.className =
      "toast-container position-fixed bottom-0 end-0 p-3";
    toastContainer.style.zIndex = "9999";
    document.body.appendChild(toastContainer);
  }

  const toastId = "toast-" + Date.now();
  const toast = document.createElement("div");
  toast.id = toastId;
  toast.className = `toast align-items-center text-bg-${type} border-0`;
  toast.setAttribute("role", "alert");
  toast.setAttribute("aria-live", "assertive");
  toast.setAttribute("aria-atomic", "true");

  toast.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">
        ${escapeHtml(message)}
      </div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" 
              data-bs-dismiss="toast" aria-label="Close"></button>
    </div>
  `;

  toastContainer.appendChild(toast);

  const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
  bsToast.show();

  toast.addEventListener("hidden.bs.toast", function () {
    toast.remove();
  });
}

// ============ UTILITY FUNCTIONS ============

function updateCurrentTime() {
  const timeElement = document.getElementById("current-time");
  if (timeElement) {
    setInterval(() => {
      const now = new Date();
      timeElement.textContent = now.toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      });
    }, 1000);
  }
}

function exportTableToCSV(tableId, filename = "export.csv") {
  const table = document.getElementById(tableId);
  if (!table) {
    showToast("Table not found", "danger");
    return;
  }

  try {
    const rows = table.querySelectorAll("tr");
    const csv = [];

    rows.forEach((row) => {
      const rowData = [];
      const cells = row.querySelectorAll("td, th");

      cells.forEach((cell) => {
        if (!cell.querySelector("button") && !cell.querySelector("a.btn")) {
          let text = cell.innerText.trim();
          text = text.replace(/"/g, '""');
          if (text.includes(",") || text.includes('"') || text.includes("\n")) {
            text = `"${text}"`;
          }
          rowData.push(text);
        }
      });

      if (rowData.length > 0) {
        csv.push(rowData.join(","));
      }
    });

    const csvContent = csv.join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");

    a.href = url;
    a.download = filename;
    a.click();

    window.URL.revokeObjectURL(url);
    showToast("Export completed successfully", "success");
  } catch (error) {
    console.error("Export error:", error);
    showToast("Export failed", "danger");
  }
}

function searchTable(tableId, searchTerm) {
  const table = document.getElementById(tableId);
  if (!table) return;

  const rows = table.querySelectorAll("tbody tr");
  const searchLower = searchTerm.toLowerCase();
  let visibleCount = 0;

  rows.forEach((row) => {
    const text = row.textContent.toLowerCase();
    const isVisible = text.includes(searchLower);
    row.style.display = isVisible ? "" : "none";
    if (isVisible) visibleCount++;
  });

  const noResultsRow = table.querySelector(".no-results-row");
  if (visibleCount === 0 && !noResultsRow) {
    const tbody = table.querySelector("tbody");
    const colCount = table.querySelectorAll("thead th").length;
    const row = document.createElement("tr");
    row.className = "no-results-row";
    row.innerHTML = `
      <td colspan="${colCount}" class="text-center py-4">
        <i class="fas fa-search fa-2x text-muted mb-2"></i>
        <p class="text-muted">No results found for "${escapeHtml(
          searchTerm
        )}"</p>
      </td>
    `;
    tbody.appendChild(row);
  } else if (visibleCount > 0 && noResultsRow) {
    noResultsRow.remove();
  }
}

function showConfirm(message, callback) {
  if (confirm(message)) {
    callback();
  }
}

function showLoading() {
  let overlay = document.getElementById("loading-overlay");
  if (!overlay) {
    overlay = document.createElement("div");
    overlay.id = "loading-overlay";
    overlay.className = "loading-overlay";
    overlay.innerHTML = `
      <div class="spinner-border text-primary" role="status" style="width: 3rem; height: 3rem;">
        <span class="visually-hidden">Loading...</span>
      </div>
    `;
    document.body.appendChild(overlay);
  }
  overlay.style.display = "flex";
}

function hideLoading() {
  const overlay = document.getElementById("loading-overlay");
  if (overlay) {
    overlay.style.display = "none";
  }
}

// ============ RESPONSIVE TABLE ============

function initResponsiveTable() {
  const tables = document.querySelectorAll(".table-responsive");

  tables.forEach((container) => {
    const table = container.querySelector("table");
    if (!table) return;

    if (window.innerWidth < 768) {
      const scrollHint = document.createElement("div");
      scrollHint.className =
        "alert alert-info alert-dismissible fade show mt-2";
      scrollHint.innerHTML = `
        <i class="fas fa-hand-point-right me-2"></i>
        Swipe left to see more columns
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
      `;

      if (
        !container.nextSibling ||
        !container.nextSibling.classList?.contains("alert-info")
      ) {
        container.parentNode.insertBefore(scrollHint, container.nextSibling);

        setTimeout(() => {
          try {
            const alert = bootstrap.Alert.getOrCreateInstance(scrollHint);
            alert.close();
          } catch (e) {
            scrollHint.remove();
          }
        }, 3000);
      }
    }
  });
}

// ============ SMOOTH SCROLL ============

function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
    anchor.addEventListener("click", function (e) {
      const href = this.getAttribute("href");
      if (href === "#" || href === "#!") return;

      e.preventDefault();
      const target = document.querySelector(href);
      if (target) {
        target.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }
    });
  });
}

// ============ UTILITY HELPERS ============

function escapeHtml(text) {
  const map = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  };
  return String(text).replace(/[&<>"']/g, (m) => map[m]);
}

function debounce(func, wait) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

// ============ GLOBAL NAMESPACE ============

window.CampusHub = {
  showToast,
  exportTableToCSV,
  searchTable,
  showConfirm,
  showLoading,
  hideLoading,
  showFieldError,
  clearFieldError,
  escapeHtml,
  debounce,
};

// ============ ERROR HANDLING ============

window.addEventListener("error", function (e) {
  console.error("Global error:", e.error);
});

window.addEventListener("unhandledrejection", function (e) {
  console.error("Unhandled promise rejection:", e.reason);
});

console.log("✅ Campus Hub JavaScript initialized successfully");
