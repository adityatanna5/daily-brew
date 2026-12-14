// Loads product details and offer banner strictly from JSON config files.

function getParams() {
  return new URLSearchParams(window.location.search);
}

function getSlug(params) {
  const raw = (params.get("product") || "classic-cold-brew").toLowerCase();
  return raw.replace(/[^a-z0-9-]/g, "") || "classic-cold-brew";
}

function getTestDate(params) {
  const override = params.get("now");
  if (override && /^\d{4}-\d{2}-\d{2}$/.test(override)) {
    return override;
  }
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function renderOffer(offer, todayStr) {
  const banner = document.getElementById("offer-banner");
  const isActive = Boolean(
    offer && offer.start && offer.end && todayStr >= offer.start && todayStr <= offer.end
  );
  if (!isActive) {
    banner.hidden = true;
    return;
  }

  document.getElementById("offer-text").textContent = offer.text;
  const codeWrap = document.getElementById("offer-code-wrap");
  if (offer.code) {
    document.getElementById("offer-code").textContent = offer.code;
    codeWrap.hidden = false;
  } else {
    codeWrap.hidden = true;
  }
  banner.hidden = false;
}

function renderProduct(p) {
  document.title = `${p.title} – Daily Brew`;

  const img = document.getElementById("product-image");
  img.src = p.image;
  img.alt = p.image_alt || p.title;

  const badge = document.getElementById("product-badge");
  if (p.badge) {
    badge.textContent = p.badge;
    badge.hidden = false;
  } else {
    badge.hidden = true;
  }

  document.getElementById("product-title").textContent = p.title;
  document.getElementById("product-subtitle").textContent = p.subtitle || "";

  const cur = p.currency || "₹";
  const pctOff = p.mrp > p.price ? Math.round(((p.mrp - p.price) / p.mrp) * 100) : 0;

  document.getElementById("product-price").textContent = `${cur}${p.price}`;
  document.getElementById("product-mrp").textContent = p.mrp > p.price ? `${cur}${p.mrp}` : "";
  const discountEl = document.getElementById("product-discount");
  discountEl.textContent = pctOff > 0 ? `${pctOff}% OFF` : "";
  discountEl.hidden = pctOff <= 0;

  document.getElementById("sticky-price").textContent = `${cur}${p.price}`;
  document.getElementById("sticky-discount").textContent = pctOff > 0 ? `Save ${pctOff}%` : "";

  const rating = p.reviews || { average: 0, count: 0, items: [] };
  document.getElementById("rating-summary").textContent =
    `★ ${rating.average.toFixed(1)} (${rating.count} reviews)`;
  document.getElementById("reviews-badge").textContent =
    `★ ${rating.average.toFixed(1)} / 5 · ${rating.count} ratings`;

  // Benefits
  const benefitsList = document.getElementById("benefits-list");
  benefitsList.replaceChildren();
  (p.benefits || []).forEach((b) => {
    const li = document.createElement("li");
    const title = document.createElement("span");
    title.className = "benefit-title";
    title.textContent = b.title;
    const detail = document.createElement("span");
    detail.className = "benefit-detail";
    detail.textContent = b.detail;
    li.append(title, detail);
    benefitsList.appendChild(li);
  });

  // Ingredients & How to serve
  document.getElementById("product-ingredients").textContent = p.ingredients || "";
  const serveList = document.getElementById("serve-list");
  serveList.replaceChildren();
  (p.how_to_serve || []).forEach((step) => {
    const li = document.createElement("li");
    li.textContent = step;
    serveList.appendChild(li);
  });

  // Accessible FAQs via <details>
  const faqList = document.getElementById("faq-list");
  faqList.replaceChildren();
  (p.faqs || []).forEach((item) => {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = item.q;
    const ans = document.createElement("p");
    ans.textContent = item.a;
    details.append(summary, ans);
    faqList.appendChild(details);
  });

  // Reviews
  const reviewsList = document.getElementById("reviews-list");
  reviewsList.replaceChildren();
  (rating.items || []).forEach((rev) => {
    const card = document.createElement("article");
    card.className = "review-item";
    const meta = document.createElement("div");
    meta.className = "review-meta";
    const author = document.createElement("span");
    author.className = "review-author";
    author.textContent = rev.author;
    const stars = document.createElement("span");
    stars.textContent = `${"★".repeat(rev.rating)} · ${rev.date}`;
    meta.append(author, stars);

    const text = document.createElement("p");
    text.className = "review-text";
    text.textContent = rev.text;
    card.append(meta, text);
    reviewsList.appendChild(card);
  });
}

function wireSwitcherAndCart(slug, nowParam) {
  const suffix = nowParam ? `&now=${encodeURIComponent(nowParam)}` : "";
  const classicLink = document.getElementById("link-classic");
  const hazelnutLink = document.getElementById("link-hazelnut");
  classicLink.href = `?product=classic-cold-brew${suffix}`;
  hazelnutLink.href = `?product=hazelnut-cold-brew${suffix}`;
  classicLink.classList.toggle("active", slug === "classic-cold-brew");
  hazelnutLink.classList.toggle("active", slug === "hazelnut-cold-brew");

  function handleAdd() {
    const qty = document.getElementById("qty-select").value;
    const title = document.getElementById("product-title").textContent;
    document.getElementById("cart-feedback").textContent =
      `Added ${qty} × ${title} to cart (demo).`;
  }

  document.getElementById("add-to-cart").addEventListener("click", handleAdd);
  document.getElementById("sticky-add").addEventListener("click", handleAdd);
}

async function init() {
  const params = getParams();
  const slug = getSlug(params);
  const nowParam = params.get("now");
  const todayStr = getTestDate(params);

  wireSwitcherAndCart(slug, nowParam);

  try {
    const [offerRes, prodRes] = await Promise.all([
      fetch("config/offer.json"),
      fetch(`data/${slug}.json`),
    ]);
    if (offerRes.ok) {
      const offer = await offerRes.json();
      renderOffer(offer, todayStr);
    }
    if (!prodRes.ok) {
      throw new Error(`Product "${slug}" not found`);
    }
    const product = await prodRes.json();
    renderProduct(product);
  } catch (err) {
    const box = document.getElementById("error-box");
    box.textContent = `Could not load page data: ${err.message}`;
    box.hidden = false;
  }
}

document.addEventListener("DOMContentLoaded", init);
