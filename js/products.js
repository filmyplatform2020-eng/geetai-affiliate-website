/* ========================================
   GeetAI Studio — Product Data & Rendering
   ======================================== */

const AFFILIATE_TAG = "geetai-21";

/* ---- Real Amazon Product Data (verified from live feed) ---- */
const amazonProducts = [
  {
    id: "amz-001",
    name: "OnePlus Nord 6 | 8GB+256GB | Pitch Black | Snapdragon 8s Gen 4",
    image: "https://m.media-amazon.com/images/I/614tE-mOJeL._SL1500_.jpg",
    category: "electronics",
    brand: "OnePlus",
    dealPrice: 42999,
    rating: 4.2,
    reviewCount: 3200,
    asin: "B0GRB3FBBB",
    link: ""
  },
  {
    id: "amz-002",
    name: "Redmi Pad 2 Wi-Fi + Cellular, Active Pen Support, 27.94cm (11 inch) Display",
    image: "https://m.media-amazon.com/images/I/71cXQm1s52L._SL1500_.jpg",
    category: "electronics",
    brand: "Redmi",
    dealPrice: 21999,
    rating: 4.1,
    reviewCount: 1800,
    asin: "B0FBRV6W9B",
    link: ""
  },
  {
    id: "amz-003",
    name: "iQOO Z10 Lite 5G (Titanium Blue 2026, 4GB RAM, 64GB Storage)",
    image: "https://m.media-amazon.com/images/I/613RKG4NCgL._SL1200_.jpg",
    category: "electronics",
    brand: "iQOO",
    dealPrice: 16999,
    rating: 4.2,
    reviewCount: 4100,
    asin: "B0H1JG89ZB",
    link: ""
  },
  {
    id: "amz-004",
    name: "REDMI A7 Pro 5G (Mist Blue, 4GB RAM, 64GB Storage) | Segment Best AI Features",
    image: "https://m.media-amazon.com/images/I/71eQsL8sqcL._SL1500_.jpg",
    category: "electronics",
    brand: "REDMI",
    dealPrice: 13999,
    rating: 4.1,
    reviewCount: 3200,
    asin: "B0GS5Y7QBF",
    link: ""
  },
  {
    id: "amz-005",
    name: "Casio Vintage A-158WA-1Q Digital Grey Dial Unisex Watch",
    image: "https://m.media-amazon.com/images/I/61ybeKQto8L._SL1440_.jpg",
    category: "watches",
    brand: "Casio",
    dealPrice: 2695,
    rating: 4.4,
    reviewCount: 45000,
    asin: "B000GAYQJ0",
    link: ""
  },
  {
    id: "amz-006",
    name: "OnePlus Nord Buds 3r TWS Earbuds up to 54 Hours Playback, 2-Mic AI ENC",
    image: "https://m.media-amazon.com/images/I/51nBTTG3hNL._SL1500_.jpg",
    category: "audio",
    brand: "OnePlus",
    dealPrice: 1799,
    rating: 4.1,
    reviewCount: 8900,
    asin: "B0FMDL81GS",
    link: ""
  },
  {
    id: "amz-007",
    name: "OnePlus Bullets Wireless Z3 in-Ear Neckband with 12.4mm Drivers, 3D Spatial Audio",
    image: "https://m.media-amazon.com/images/I/51vT4GzBObL._SL1500_.jpg",
    category: "audio",
    brand: "OnePlus",
    dealPrice: 1749,
    rating: 4.2,
    reviewCount: 2920,
    asin: "B0FBRGKXHG",
    link: ""
  },
  {
    id: "amz-008",
    name: "Ambrane Magsafe Wireless 10000mAh Fast Charging USB Type-C Power Bank",
    image: "https://m.media-amazon.com/images/I/61H84kDDNFL._SL1500_.jpg",
    category: "electronics",
    brand: "Ambrane",
    dealPrice: 1749,
    rating: 4.1,
    reviewCount: 5800,
    asin: "B0D9S87H53",
    link: ""
  },
  {
    id: "amz-009",
    name: "EvoFox One S V2 Universal 3-Mode Wireless Gaming Controller",
    image: "https://m.media-amazon.com/images/I/61JXE-Hrh7L._SL1500_.jpg",
    category: "computers",
    brand: "EvoFox",
    dealPrice: 1599,
    rating: 4.4,
    reviewCount: 12500,
    asin: "B0DZ6T16SD",
    link: ""
  },
  {
    id: "amz-010",
    name: "realme Buds T200x True Wireless Earbuds with 12.4mm Dynamic Bass Driver",
    image: "https://m.media-amazon.com/images/I/61Ow0V-mzkL._SL1500_.jpg",
    category: "audio",
    brand: "realme",
    dealPrice: 1454,
    rating: 4.1,
    reviewCount: 4200,
    asin: "B0FBR6HGXM",
    link: ""
  },
  {
    id: "amz-011",
    name: "boAt Airdopes 219, 4Mics ENx, 40H Battery, Best in Segment for Calling",
    image: "https://m.media-amazon.com/images/I/61oPWuyuT2L._SL1500_.jpg",
    category: "audio",
    brand: "boAt",
    dealPrice: 1099,
    rating: 3.8,
    reviewCount: 1180,
    asin: "B0FC2YFSN4",
    link: ""
  },
  {
    id: "amz-012",
    name: "Atomic Habits: Tiny Changes, Remarkable Results by James Clear",
    image: "https://m.media-amazon.com/images/I/91bYsX41DVL._SL1500_.jpg",
    category: "books",
    brand: "James Clear",
    dealPrice: 480,
    rating: 4.6,
    reviewCount: 142000,
    asin: "1847941834",
    link: ""
  }
];

/* ---- Dummy SaaS Product Data ---- */
const saasProducts = [
  {
    id: "saas-001",
    logo: "",
    name: "Jasper AI",
    description: "AI-powered content creation platform for blog posts, social media, ads, and marketing copy. Save 40% with annual plan.",
    category: "AI",
    pricing: "Starts at ₹1,599/mo",
    pricingAnnual: "₹15,990/yr",
    freeTier: true,
    cta: "Try Jasper AI",
    link: ""
  },
  {
    id: "saas-002",
    logo: "",
    name: "Notion",
    description: "All-in-one workspace for notes, docs, wikis, and project management. Connect your team's knowledge.",
    category: "Business",
    pricing: "Free / ₹750/mo Pro",
    pricingAnnual: "₹7,200/yr",
    freeTier: true,
    cta: "Get Notion",
    link: ""
  },
  {
    id: "saas-003",
    logo: "",
    name: "Cursor",
    description: "AI-first code editor built on VSCode. Tab autocomplete, inline editing, and chat. Built for developers.",
    category: "Development",
    pricing: "Free / ₹1,500/mo Pro",
    pricingAnnual: "₹14,400/yr",
    freeTier: true,
    cta: "Try Cursor",
    link: ""
  },
  {
    id: "saas-004",
    logo: "",
    name: "Adobe Express",
    description: "Quick and easy AI-powered design tool. Templates, photo editing, and brand kits. Alternative to Canva.",
    category: "Design",
    pricing: "Free / ₹899/mo Premium",
    pricingAnnual: "₹8,500/yr",
    freeTier: true,
    cta: "Try Adobe Express",
    link: ""
  },
  {
    id: "saas-005",
    logo: "",
    name: "Typeform",
    description: "Interactive forms, surveys, and quizzes with a beautiful conversational interface. Boost response rates.",
    category: "Marketing",
    pricing: "Starts at ₹1,250/mo",
    pricingAnnual: "₹12,500/yr",
    freeTier: true,
    cta: "Try Typeform",
    link: ""
  },
  {
    id: "saas-006",
    logo: "",
    name: "Make (Integromat)",
    description: "Visual automation platform to connect apps and automate workflows. Powerful no-code scenario builder.",
    category: "Development",
    pricing: "Free / ₹750/mo Core",
    pricingAnnual: "₹7,200/yr",
    freeTier: true,
    cta: "Try Make",
    link: ""
  }
];

/* ---- Categories --- */
const amazonCategories = [
  { id: "all", label: "All Deals" },
  { id: "audio", label: "Audio" },
  { id: "electronics", label: "Electronics" }
];

const saasCategories = [
  { id: "all", label: "All Tools" },
  { id: "AI", label: "AI" },
  { id: "Development", label: "Development" },
  { id: "Marketing", label: "Marketing" },
  { id: "Design", label: "Design" },
  { id: "Business", label: "Business" }
];

/* ---- Price Formatter (Indian Rupees) ---- */
function formatPrice(price) {
  if (price === undefined || price === null) return "";
  return "₹" + price.toLocaleString("en-IN");
}

/* ---- Discount Calculator ---- */
function calcDiscount(original, deal) {
  if (!original || original <= 0) return 0;
  return Math.round(((original - deal) / original) * 100);
}

/* ---- Affiliate Link Builder ---- */
function buildAffiliateLink(asin, tag) {
  tag = tag || AFFILIATE_TAG;
  return `https://www.amazon.in/dp/${asin}?tag=${tag}&linkCode=ogi&th=1&psc=1`;
}

function buildGenericAffiliateLink(productLink, source) {
  if (productLink && productLink.length > 0) return productLink;
  return `#?utm_source=geetaistudio&utm_medium=referral&utm_campaign=${source || "deals"}`;
}

/* ---- Render Amazon Product Card ---- HTML ---- */
function renderAmazonCard(product) {
  const discount = calcDiscount(product.originalPrice, product.dealPrice);
  const link = product.link || buildAffiliateLink(product.asin);
  const hasOriginal = product.originalPrice && product.originalPrice > product.dealPrice;

  return `
    <article class="card fade-in" data-category="${product.category}" data-price="${product.dealPrice}" data-discount="${discount}">
      <div class="card-image">
        ${product.image
          ? `<img src="${product.image}" alt="${product.name}" loading="lazy">`
          : `<span class="placeholder-img" aria-hidden="true">🛍️</span>`}
        ${discount > 0 ? `<span class="discount-badge">-${discount}%</span>` : ""}
      </div>
      <div class="card-body">
        <h3>${product.name}</h3>
        <div class="price-row">
          ${hasOriginal ? `<span class="price-original">${formatPrice(product.originalPrice)}</span>` : ""}
          <span class="price-deal">${formatPrice(product.dealPrice)}</span>
          ${discount > 0 ? `<span class="price-saving">Save ${discount}%</span>` : ""}
        </div>
        <div class="card-footer">
          <a href="${link}"
             target="_blank"
             rel="noopener sponsored nofollow"
             class="btn btn-amazon"
             data-affiliate="amazon"
             data-product-id="${product.id}"
             data-product-name="${encodeURIComponent(product.name)}"
             aria-label="View ${product.name} on Amazon">
            View on Amazon
          </a>
        </div>
      </div>
    </article>`;
}

/* ---- Render SaaS Product Card HTML ---- */
function renderSaaSCard(product) {
  const link = buildGenericAffiliateLink(product.link, "saas");

  return `
    <article class="card card-saas fade-in" data-category="${product.category}" data-price="0" data-discount="0">
      <div class="card-image">
        ${product.logo
          ? `<img src="${product.logo}" alt="${product.name} logo" loading="lazy">`
          : `<span class="placeholder-img" aria-hidden="true">${product.name.charAt(0)}</span>`}
      </div>
      <div class="card-body">
        <span class="tag tag-category">${product.category}</span>
        <h3>${product.name}</h3>
        <p class="card-desc">${product.description}</p>
        <div class="price-row">
          <span class="price-deal">${product.pricing}</span>
          ${product.pricingAnnual ? `<span class="price-period">${product.pricingAnnual}</span>` : ""}
        </div>
        <div class="card-footer">
          ${product.freeTier
            ? `<span class="tag tag-category" style="background: var(--success-bg); color: var(--success);">Free Tier</span>`
            : ""}
          <a href="${link}"
             target="_blank"
             rel="noopener sponsored nofollow"
             class="btn btn-primary btn-sm"
             data-affiliate="saas"
             data-product-id="${product.id}"
             data-product-name="${encodeURIComponent(product.name)}"
             aria-label="Visit ${product.name}">
            ${product.cta}
          </a>
        </div>
      </div>
    </article>`;
}

/* ---- Populate Grid ---- */
function populateAmazonGrid(containerSelector, products, filterFn) {
  const container = document.querySelector(containerSelector);
  if (!container) return;

  const filtered = filterFn ? amazonProducts.filter(filterFn) : amazonProducts;
  container.innerHTML = filtered.map(p => renderAmazonCard(p)).join("");

  observeFadeIns();
}

function populateSaaSGrid(containerSelector, products, filterFn) {
  const container = document.querySelector(containerSelector);
  if (!container) return;

  const filtered = filterFn ? saasProducts.filter(filterFn) : saasProducts;
  container.innerHTML = filtered.map(p => renderSaaSCard(p)).join("");

  observeFadeIns();
}

/* ---- Observe fade-in elements ---- */
let fadeObserver = null;

function observeFadeIns() {
  if (fadeObserver) fadeObserver.disconnect();

  fadeObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          fadeObserver.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1, rootMargin: "0px 0px -30px 0px" }
  );

  document.querySelectorAll(".fade-in").forEach((el) => {
    fadeObserver.observe(el);
  });
}
