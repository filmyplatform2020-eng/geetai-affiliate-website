# GeetAI Studio — Affiliate Website

Production-ready affiliate website template for showcasing AI tools, SaaS products, and Amazon deals.

## File Structure

```
geetaistudio-website/
├── index.html                  # Main landing page
├── deals/
│   ├── amazon-deals.html       # Amazon affiliate deal listing
│   └── saas-tools.html         # SaaS & AI tools showcase
├── css/
│   └── style.css               # Complete stylesheet (dark/light theme)
├── js/
│   ├── main.js                 # Core functionality (theme, filters, tracking)
│   └── products.js             # Product data + rendering functions
└── README.md
```

## Quick Start

Open `index.html` in a browser. No build step. No dependencies.

```bash
open index.html
```

## Features

- **Dark/light theme** — toggled with button, persisted in localStorage, respects system preference
- **Mobile responsive** — hamburger menu, stacked grids, touch-friendly
- **Product filtering** — filter by category, sort by price/discount
- **Affiliate link tracking** — clicks logged to console (swap for Google Analytics / gtag)
- **Lazy loading** — Intersection Observer for fade-in animations and images
- **Indian Rupee pricing** — formatted as ₹ with en-IN locale
- **Zero dependencies** — pure HTML/CSS/JS, no frameworks

## Deployment

### 1. Push to GitHub

```bash
cd /Users/aniket/Desktop/BALCK\ BOX/geetaistudio-website
git init
git add .
git commit -m "Initial commit — GeetAI Studio affiliate site"
gh repo create geetaistudio-website --source=. --public --push
```

### 2. Deploy with Coolify

1. Open your Coolify dashboard
2. New Service → **Static Site**
3. Connect your GitHub repo (`your-org/geetaistudio-website`)
4. Set **Publish Directory** to `.` (root)
5. Set **Build Command** to `echo "No build needed"`
6. Deploy

Coolify will serve the static files and auto-deploy on every `git push`.

### 3. Alternative: Deploy to Netlify / Vercel

Drag and drop the folder onto Netlify, or connect the GitHub repo. Both work with zero configuration.

## Adding Real Product Data

### Amazon Products

Edit `js/products.js` — the `amazonProducts` array. Each product object:

```js
{
  id: "amz-001",
  name: "Product Name",
  image: "https://m.media-amazon.com/images/I/...",
  category: "audio",          // audio | electronics | wearables
  brand: "Brand Name",
  originalPrice: 5999,        // MRP in ₹ (number, no commas)
  dealPrice: 1499,            // Current price in ₹
  rating: 4.3,                // 0-5
  reviewCount: 28500,
  asin: "B0CH34VXYZ",         // Amazon ASIN (from product URL)
  link: ""                    // Leave empty — auto-built from ASIN
}
```

To add more categories, update the `amazonCategories` array in `products.js` and add filter buttons in `deals/amazon-deals.html`.

### SaaS Products

Edit the `saasProducts` array in `js/products.js`:

```js
{
  id: "saas-001",
  logo: "/images/jasper.png",  // URL or local path
  name: "Jasper AI",
  description: "Short description...",
  category: "AI",              // AI | Development | Marketing | Design | Business
  pricing: "Starts at ₹1,599/mo",
  pricingAnnual: "₹15,990/yr",
  freeTier: true,
  cta: "Try Jasper AI",
  link: "https://jasper.ai?via=geetai"
}
```

### Update Affiliate Tag

Change `AFFILIATE_TAG` at the top of `js/products.js` from `"geetai-21"` to your actual Amazon Associates tag.

### Images

Use HTTPS image URLs. For Amazon products, use `https://m.media-amazon.com/images/I/...` URLs from product pages. For SaaS logos, upload to `/images/` or use a CDN.

## Performance

- No JavaScript frameworks — ~3 KB of minified JS total
- CSS custom properties theme switch — zero repaint cost
- `preconnect` for Google Fonts
- `loading="lazy"` on images
- Pure CSS animations with `prefers-reduced-motion` support

## Accessibility

- Semantic HTML5 landmarks (`header`, `main`, `nav`, `footer`)
- ARIA labels on interactive elements
- `sr-only` class for screen-reader-only text
- Proper heading hierarchy
- Color contrast meets WCAG AA in both themes
- Keyboard-navigable filters and navigation

## Analytics Setup

Replace the `console.log` in `main.js` (affiliate click handler) with your analytics:

```js
if (typeof gtag !== "undefined") {
  gtag("event", "affiliate_click", {
    affiliate_type: affiliate,
    product_id: productId,
    product_name: decodeURIComponent(productName)
  });
}
```

Add your Google Analytics tag to `<head>` in each HTML file.

## License

MIT — use freely for your own affiliate site.
