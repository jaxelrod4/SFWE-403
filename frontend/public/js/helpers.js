// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the shared rendering and dialog helpers.

// Shared display helpers. These only format text or create small HTML pieces.
function findElement(selector, parent = document) {
  return parent.querySelector(selector);
}
function findAll(selector, parent = document) {
  return Array.from(parent.querySelectorAll(selector));
}
const app = document.getElementById("app");
const overlay = document.getElementById("overlay");
let currentFormHandler = null;
let previouslyFocusedElement = null;
// Display user/API text safely instead of treating it as HTML markup.
function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
const getInitials = (value) =>
  String(value || "?")
    .split(/[\s@._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((s) => s[0].toUpperCase())
    .join("");
const formatQuantity = (value) =>
  Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 3 });
const formatDate = (value) =>
  value
    ? new Date(
        value.length === 10 ? value + "T12:00:00" : value,
      ).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
      })
    : "—";
const getToday = () =>
  new Date().toLocaleDateString(undefined, {
    month: "long",
    day: "numeric",
    year: "numeric",
  });
function showMessage(message, bad = false) {
  const node = document.createElement("div");
  node.className = "toast" + (bad ? " bad" : "");
  node.textContent = message;
  findElement("#toasts").append(node);
  setTimeout(() => node.remove(), 5500);
}
function renderLogo() {
  return `<div class="brand">
    <span class="logo-symbol">${getIcon("plus")}</span
    ><span>clms<small>LABORATORY WORKSPACE</small></span>
  </div>`;
}
function renderHeading(
  title,
  subtitle,
  actions = "",
  kicker = "YOUR LABORATORY, AT A GLANCE",
) {
  return `${appState.sampleMode ? '<div class="sample-banner"><span><strong>Sample workspace.</strong> Changes stay in this tab. API calls are simulated.</span><button data-action="live">Connect live API ↗</button></div>' : ""}<div class="page-heading"><div><div class="eyebrow">${kicker}</div><h1>${title}</h1><p>${subtitle}</p></div><div class="page-actions">${actions}</div></div>`;
}
const renderButton = (action, label, glyph = "plus", secondary = false) =>
  `<button
    class="button ${secondary ? "secondary" : ""}"
    data-action="${action}"
  >
    ${getIcon(glyph)}${label}
  </button>`;
const renderEmptyMessage = (title, detail = "", glyph = "box") =>
  `<div class="empty">
    ${getIcon(glyph)}<strong>${escapeHtml(title)}</strong>${escapeHtml(detail)}
  </div>`;
function renderTable(
  headers,
  rows,
  emptyTitle = "Nothing here yet",
  emptyDetail = "New records will appear here.",
) {
  return `<div class="table-wrap">
    <table>
      <thead>
        <tr>
          ${headers.map((h) => `<th scope="col">${h}</th>`).join("")}
        </tr>
      </thead>
      <tbody>
        ${
          rows ||
          `<tr>
            <td colspan="${headers.length}">
              ${renderEmptyMessage(emptyTitle, emptyDetail)}
            </td>
          </tr>`
        }
      </tbody>
    </table>
  </div>`;
}
function renderSearchBox(text, hint) {
  return `<div class="table-tools">
    <div class="search">
      ${getIcon("search")}<input
        id="search"
        aria-label="${escapeHtml(text)}"
        placeholder="${escapeHtml(text)}"
        value="${escapeHtml(appState.searchText)}"
      />
    </div>
    <span class="muted" style="font-size:10px">${hint}</span>
  </div>`;
}
function filterRecords(records) {
  const q = appState.searchText.toLowerCase();
  return records.filter((r) => JSON.stringify(r).toLowerCase().includes(q));
}
function createInput(
  name,
  label,
  type = "text",
  value = "",
  required = false,
  extra = "",
) {
  const id = `field-${name}`;
  return `<div class="field">
    <label for="${id}">${label}${required ? " *" : ""}</label
    ><input
      id="${id}"
      name="${name}"
      type="${type}"
      value="${escapeHtml(value)}"
      ${required ? "required" : ""}
      ${type === "password" ? 'minlength="8" autocomplete="new-password"' : ""}
      ${extra}
    />
  </div>`;
}
function renderFormButtons(label = "Save changes") {
  return `<div class="form-footer full">
    <button type="button" class="button secondary" data-action="close">
      Cancel</button
    ><button type="submit" class="button">${label} ${getIcon("arrow")}</button>
  </div>`;
}
function showDialog(
  title,
  subtitle,
  body,
  onSubmit = null,
  wide = false,
  required = false,
) {
  previouslyFocusedElement = document.activeElement;
  currentFormHandler = onSubmit;
  app.inert = true;
  overlay.innerHTML = `<div
    class="overlay"
    ${required ? "" : 'data-dismiss="true"'}
  >
    <section
      class="modal ${wide ? "wide" : ""}"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
      ${required ? 'data-required="true"' : ""}
    >
      <div class="modal-head">
        <div>
          <h2 id="modal-title">${title}</h2>
          <p>${subtitle}</p>
        </div>
        ${required ? "" : `<button class="icon-button" data-action="close" aria-label="Close dialog">${getIcon("close")}</button>`}
      </div>
      <div class="modal-body">
        ${
          onSubmit
            ? `<form id="modal-form">
                <div id="form-error" role="alert"></div>
                ${body}
              </form>`
            : body
        }
      </div>
    </section>
  </div>`;
  requestAnimationFrame(() =>
    findElement("input,select,button", overlay)?.focus(),
  );
}
function closeDialog() {
  overlay.innerHTML = "";
  currentFormHandler = null;
  app.inert = false;
  previouslyFocusedElement?.focus?.();
}
