/* ========================================
   GeetAI Studio — Core JavaScript
   ======================================== */

(function () {
  "use strict";

  /* ======================================
     Theme Toggle
     ====================================== */
  const THEME_KEY = "geetai-theme";

  function getTheme() {
    const stored = localStorage.getItem(THEME_KEY);
    if (stored) return stored;
    return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    const toggle = document.getElementById("theme-toggle");
    if (toggle) {
      toggle.setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
      toggle.innerHTML = theme === "dark" ? "☀️" : "🌙";
    }
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute("data-theme") || "dark";
    const next = current === "dark" ? "light" : "dark";
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(getTheme());
  });

  document.addEventListener("click", function (e) {
    if (e.target.closest("#theme-toggle")) {
      toggleTheme();
    }
  });

  /* ======================================
     Mobile Menu
     ====================================== */
  document.addEventListener("click", function (e) {
    const toggle = e.target.closest("#menu-toggle");
    if (!toggle) return;

    const links = document.getElementById("nav-links");
    if (!links) return;

    toggle.classList.toggle("active");
    links.classList.toggle("open");
  });

  /* ======================================
     Smooth Scroll for Anchor Links
     ====================================== */
  document.addEventListener("click", function (e) {
    const link = e.target.closest('a[href^="#"]');
    if (!link) return;

    const target = document.querySelector(link.getAttribute("href"));
    if (!target) return;

    e.preventDefault();
    target.scrollIntoView({ behavior: "smooth", block: "start" });

    /* Close mobile menu after navigation */
    const menuToggle = document.getElementById("menu-toggle");
    const navLinks = document.getElementById("nav-links");
    if (menuToggle && navLinks && navLinks.classList.contains("open")) {
      menuToggle.classList.remove("active");
      navLinks.classList.remove("open");
    }
  });

  /* ======================================
     Filter Buttons
     ====================================== */
  document.addEventListener("click", function (e) {
    const btn = e.target.closest("[data-filter]");
    if (!btn) return;

    const filter = btn.getAttribute("data-filter");
    const group = btn.closest(".filter-group");
    const gridId = btn.closest(".filters-bar")?.getAttribute("data-grid-target");

    if (group) {
      group.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    }

    if (gridId) {
      applyFilters(gridId);
    }
  });

  /* ======================================
     Sort Select
     ====================================== */
  document.addEventListener("change", function (e) {
    const select = e.target.closest(".sort-select");
    if (!select) return;

    const gridId = select.closest(".filters-bar")?.getAttribute("data-grid-target");
    if (gridId) {
      applyFilters(gridId);
    }
  });

  function applyFilters(gridId) {
    const grid = document.getElementById(gridId);
    const bar = grid?.parentElement.querySelector(".filters-bar");
    if (!grid || !bar) return;

    const activeFilter = bar.querySelector(".filter-btn.active");
    const category = activeFilter ? activeFilter.getAttribute("data-filter") : "all";
    const sortSelect = bar.querySelector(".sort-select");
    const sortBy = sortSelect ? sortSelect.value : "default";

    const cards = Array.from(grid.querySelectorAll(".card"));

    /* Filter */
    cards.forEach((card) => {
      const cardCategory = card.getAttribute("data-category");
      if (category === "all" || cardCategory === category) {
        card.style.display = "";
      } else {
        card.style.display = "none";
      }
    });

    /* Sort visible cards */
    const visible = cards.filter((c) => c.style.display !== "none");

    visible.sort((a, b) => {
      const priceA = parseFloat(a.getAttribute("data-price")) || 0;
      const priceB = parseFloat(b.getAttribute("data-price")) || 0;
      const discountA = parseFloat(a.getAttribute("data-discount")) || 0;
      const discountB = parseFloat(b.getAttribute("data-discount")) || 0;

      switch (sortBy) {
        case "price-asc":
          return priceA - priceB;
        case "price-desc":
          return priceB - priceA;
        case "discount-desc":
          return discountB - discountA;
        default:
          return 0;
      }
    });

    /* Reorder DOM */
    visible.forEach((card, i) => {
      card.style.order = i;
    });
    cards.forEach((card) => {
      if (card.style.display === "none") card.style.order = cards.length;
    });
  }

  /* ======================================
     Newsletter Signup
     ====================================== */
  document.addEventListener("submit", function (e) {
    const form = e.target.closest("#newsletter-form");
    if (!form) return;

    e.preventDefault();
    const emailInput = form.querySelector('input[type="email"]');
    const successEl = document.getElementById("newsletter-success");
    const email = emailInput?.value.trim();

    if (!email || !email.includes("@")) {
      showToast("Please enter a valid email address.");
      return;
    }

    /* Placeholder — replace with actual API call */
    console.log("[Newsletter] Signup:", email);
    emailInput.value = "";
    if (successEl) {
      successEl.style.display = "block";
      setTimeout(function () {
        successEl.style.display = "none";
      }, 5000);
    }
    showToast("Welcome aboard! Check your inbox.");
  });

  /* ======================================
     Toast Notification
     ====================================== */
  let toastTimer = null;

  function showToast(message) {
    let toast = document.getElementById("toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "toast";
      toast.className = "toast";
      toast.setAttribute("role", "status");
      toast.setAttribute("aria-live", "polite");
      document.body.appendChild(toast);
    }

    toast.textContent = message;
    toast.classList.add("show");

    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toast.classList.remove("show");
    }, 3000);
  }

  /* ======================================
     Affiliate Link Click Tracking
     ====================================== */
  document.addEventListener("click", function (e) {
    const link = e.target.closest("[data-affiliate]");
    if (!link) return;

    const affiliate = link.getAttribute("data-affiliate");
    const productId = link.getAttribute("data-product-id");
    const productName = link.getAttribute("data-product-name");

    /* Append UTM params if internal link */
    const href = link.getAttribute("href");
    if (href && !href.startsWith("#") && !href.startsWith("http")) {
      if (!href.includes("utm_source")) {
        const sep = href.includes("?") ? "&" : "?";
        link.setAttribute(
          "href",
          href + sep + "utm_source=geetaistudio&utm_medium=affiliate&utm_campaign=" + (affiliate || "deals")
        );
      }
    }

    /* Track click — replace with your analytics */
    console.log("[Affiliate Click]", {
      affiliate,
      productId,
      productName: productName ? decodeURIComponent(productName) : "unknown",
      timestamp: new Date().toISOString()
    });

    /* Optional: gtag, analytics, etc. */
    if (typeof gtag !== "undefined") {
      gtag("event", "affiliate_click", {
        affiliate_type: affiliate,
        product_id: productId,
        product_name: productName ? decodeURIComponent(productName) : ""
      });
    }
  });

  /* ======================================
     Intersection Observer — Lazy Loading
     ====================================== */
  function initLazyObserver() {
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              const el = entry.target;
              /* Lazy load images */
              if (el.tagName === "IMG" && el.dataset.src) {
                el.src = el.dataset.src;
                el.removeAttribute("data-src");
              }
              /* Fade in elements */
              if (el.classList.contains("fade-in")) {
                el.classList.add("visible");
              }
              observer.unobserve(el);
            }
          });
        },
        { threshold: 0.1, rootMargin: "0px 0px 50px 0px" }
      );

      document.querySelectorAll("img[data-src], .fade-in").forEach(function (el) {
        observer.observe(el);
      });
    } else {
      /* Fallback: show all */
      document.querySelectorAll(".fade-in").forEach(function (el) {
        el.classList.add("visible");
      });
    }
  }

  document.addEventListener("DOMContentLoaded", initLazyObserver);

  /* ======================================
     System Theme Change Listener
     ====================================== */
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (e) {
    /* Only auto-switch if user hasn't manually set preference */
    if (!localStorage.getItem(THEME_KEY)) {
      applyTheme(e.matches ? "dark" : "light");
    }
  });

  /* Expose for use in products.js */
  window.GeetAI = {
    showToast: showToast,
    observeFadeIns: initLazyObserver
  };
})();
