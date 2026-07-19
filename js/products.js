/* ========================================
   GeetAI Studio — Product Data & Rendering
   ======================================== */

const AFFILIATE_TAG = "geetai-21";

/* ---- Dummy Amazon Product Data ---- */
const amazonProducts = [
  {
    id: "amz-001",
    name: "Noise Buds X Pro True Wireless Earbuds — 50dB ANC, 120H Playtime, Low Latency Mode",
    image: "",
    category: "audio",
    brand: "Noise",
    originalPrice: 5999,
    dealPrice: 1499,
    rating: 4.3,
    reviewCount: 28500,
    asin: "B0CH34VXYZ",
    link: ""
  },
  {
    id: "amz-002",
    name: "Samsung Galaxy Tab S9 FE — 10.9″ TFT LCD, S Pen, 128GB, Wi-Fi Tablet",
    image: "",
    category: "electronics",
    brand: "Samsung",
    originalPrice: 44999,
    dealPrice: 25999,
    rating: 4.5,
    reviewCount: 6200,
    asin: "B0CH35ABCD",
    link: ""
  },
  {
    id: "amz-003",
    name: "Fire-Boltt Ultra 3 Smartwatch — 1.96″ AMOLED Display, Bluetooth Calling, 100+ Sports Modes",
    image: "",
    category: "wearables",
    brand: "Fire-Boltt",
    originalPrice: 12999,
    dealPrice: 1899,
    rating: 4.2,
    reviewCount: 45000,
    asin: "B0CH36EFGH",
    link: ""
  },
  {
    id: "amz-004",
    name: "Sony WH-1000XM5 Wireless Noise Cancelling Headphones — 30H Battery, Multipoint Connect",
    image: "",
    category: "audio",
    brand: "Sony",
    originalPrice: 34990,
    dealPrice: 21990,
    rating: 4.7,
    reviewCount: 18200,
    asin: "B0CH37IJKL",
    link: ""
  },
  {
    id: "amz-005",
    name: "Fire TV Stick 4K Max — Next-Gen Streaming, Dolby Vision, Wi-Fi 6E",
    image: "",
    category: "electronics",
    brand: "Amazon",
    originalPrice: 6499,
    dealPrice: 3999,
    rating: 4.6,
    reviewCount: 95000,
    asin: "B0CH38MNOP",
    link: ""
  },
  {
    id: "amz-006",
    name: "OnePlus Bullets Z2 Wireless Earphones — 30H Battery, IP55 Water Resistant, Fast Charge",
    image: "",
    category: "audio",
    brand: "OnePlus",
    originalPrice: 2299,
    dealPrice: 999,
    rating: 4.3,
    reviewCount: 52000,
    asin: "B0CH39QRST",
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
  { id: "electronics", label: "Electronics" },
  { id: "wearables", label: "Wearables" }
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
          <span class="price-original">${formatPrice(product.originalPrice)}</span>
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
