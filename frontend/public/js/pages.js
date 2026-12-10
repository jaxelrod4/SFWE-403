// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the workspace page rendering.

// Screen layout. Each function returns the HTML for one part of the workspace.
function renderConnectionStatus() {
  return `<span
    id="connection"
    class="status ${appState.sampleMode ? "sample" : appState.apiConnected === false ? "offline" : ""}"
    >${appState.sampleMode ? "Sample workspace" : appState.apiConnected === null ? "Checking connection" : appState.apiConnected ? "API connected" : "API unavailable"}</span
  >`;
}
function renderLogin(message = "") {
  app.innerHTML = `<div class="login">
    <section class="login-story">
      ${renderLogo()}
      <div>
        <div class="eyebrow">A little clarity goes a long way</div>
        <h1>Better care starts<br />with a <em>clearer view.</em></h1>
        <p>
          Your people, materials, and laboratory workflows. Together in one
          considered workspace.
        </p>
      </div>
      <div class="login-bottom">
        <div>
          <strong>Connected workflows</strong>One place to move work forward
        </div>
        <div>
          <strong>Purposeful by design</strong>Built for your laboratory
        </div>
      </div>
    </section>
    <section class="login-main">
      <div class="login-box">
        <div class="mobile-brand">${renderLogo()}</div>
        <div class="eyebrow muted">Clinical Laboratory Management</div>
        <h2>Welcome back.</h2>
        <p class="intro">Sign in to your laboratory workspace.</p>
        ${message ? `<div class="error" role="alert">${escapeHtml(message)}</div>` : ""}
        <form id="login-form">
          <div class="field">
            <label for="email">Work email</label
            ><input
              id="email"
              name="email"
              type="email"
              autocomplete="username"
              placeholder="you@laboratory.com"
              required
            />
          </div>
          <div class="field">
            <label for="password">Password</label
            ><input
              id="password"
              name="password"
              type="password"
              autocomplete="current-password"
              placeholder="Enter your password"
              required
            />
          </div>
          <button class="button" type="submit">
            Sign in to workspace ${getIcon("arrow")}
          </button>
        </form>
        <div class="divider">JUST TAKING A LOOK?</div>
        <button class="button secondary" data-action="sample">
          Explore sample workspace ${getIcon("arrow")}
        </button>
        <p class="login-foot">
          Use a manager-created account for live requests.<br />Sample mode uses
          browser-only data and never contacts the API.
        </p>
      </div>
    </section>
  </div>`;
}
const pages = {
  overview: ["grid", "Overview"],
  patients: ["people", "Patients"],
  records: ["people", "Patient records"],
  inventory: ["box", "Inventory"],
  tests: ["flask", "Test runs"],
  operations: ["flask", "Operational Reports"],
  clinical: ["flask", "Clinical workflow"],
  reporting: ["grid", "Reports & audit"],
  purchases: ["grid", "Point of sale"],
  access: ["shield", "Team & access"],
};
function renderWorkspace() {
  const label = pages[appState.currentPage][1];
  app.innerHTML = `<div class="shell">
    <aside class="sidebar">
      ${renderLogo()}
      <div class="nav-label">WORKSPACE</div>
      <nav class="nav" aria-label="Main navigation">
        ${Object.entries(pages)
          .map(
            ([key, [glyph, title]]) =>
              `<button
                data-page="${key}"
                class="${appState.currentPage === key ? "active" : ""}"
                ${!canAccess(key) ? 'disabled title="This function is not available for your role"' : ""}
                ${appState.currentPage === key ? 'aria-current="page"' : ""}
                aria-label="${title}"
              >
                ${getIcon(glyph)}<span>${title}</span>${appState.currentPage === key ? '<span class="nav-arrow">↗</span>' : ""}
              </button>`,
          )
          .join("")}
      </nav>
      <div class="sidebar-bottom">
        <div class="side-note">
          <div class="eyebrow">A focused demo workspace</div>
          <p>
            Real workflows. Clear results.<br />Use Request activity to follow
            each API interaction.
          </p>
        </div>
        <div class="profile">
          <div class="avatar">${getInitials(appState.currentUser.email)}</div>
          <div class="profile-info">
            <strong>${escapeHtml(appState.currentUser.email)}</strong
            ><span>${escapeHtml(appState.currentUser.role)}</span>
          </div>
          <button
            class="icon-button"
            data-action="logout"
            title="Sign out"
            aria-label="Sign out"
          >
            ${getIcon("logout")}
          </button>
        </div>
      </div>
    </aside>
    <div class="workspace">
      <header class="topbar">
        <div class="breadcrumb">
          Workspace <span>/</span><strong>${label}</strong>
        </div>
        <div class="top-actions">
          ${isManager() ? '<button class="button ghost small" data-action="notifications">Notifications</button>' : ""}
          ${renderConnectionStatus()}<button
            class="button ghost small"
            data-action="activity"
            title="Request activity"
          >
            ${getIcon("activity")}<span>Request activity</span></button
          ><button
            class="icon-button profile-mobile"
            data-action="password"
            title="Change password"
            aria-label="Change password"
          >
            ${getIcon("lock")}</button
          ><button
            class="icon-button profile-mobile"
            data-action="logout"
            title="Sign out"
            aria-label="Sign out"
          >
            ${getIcon("logout")}
          </button>
        </div>
      </header>
      <main class="main fade-in" id="main"></main>
    </div>
  </div>`;
  renderPage();
}
function renderPatientRows(records, compact = false) {
  return records
    .map(
      (patient) =>
        `<tr>
          <td>
            <div class="person">
              <div class="avatar">${getInitials(patient.name)}</div>
              <div>
                <strong>${escapeHtml(patient.name)}</strong
                ><small>Patient #${patient.id}</small>
              </div>
            </div>
          </td>
          <td>${escapeHtml(formatDate(patient.date_of_birth))}</td>
          <td>${escapeHtml(patient.phone_number)}</td>
          ${compact ? "" : `<td>${escapeHtml(patient.insurance_provider || "—")}</td>`}
          <td>
            <span class="pill ${patient.user_account ? "" : "neutral"}"
              >${patient.user_account ? "Linked account" : "Profile only"}</span
            >
          </td>
          <td>
            <div class="row-actions">
              <button data-action="patient-view" data-id="${patient.id}">View</button
              >${compact ? "" : `<button data-action="patient-edit" data-id="${patient.id}">Edit</button>`}
            </div>
          </td>
        </tr>`,
    )
    .join("");
}

function getOverviewHtml(refreshButton) {
  const stats = [
    [
      "Patient profiles",
      isLabStaff() ? appState.patients.length : "—",
      "people",
      isLabStaff()
        ? "Available patient records"
        : "Restricted to laboratory staff",
    ],
    [
      "Inventory items",
      isManager() ? appState.inventoryItems.length : "—",
      "box",
      isManager() ? "Materials in your inventory" : "Manager access required",
    ],
    [
      "Test runs",
      isManager() ? appState.testRuns.length : "—",
      "flask",
      "Opened during this session",
    ],
    [
      "Staff accounts",
      isManager() ? appState.staffMembers.length : "—",
      "shield",
      isManager() ? "Connected team members" : "Manager access required",
    ],
  ];
  const largest = [...appState.inventoryItems]
    .sort((a, b) => Number(b.quantity) - Number(a.quantity))
    .slice(0, 5);
  const max = Math.max(...largest.map((x) => Number(x.quantity)), 1);
  return (
    renderHeading(
      "A little clarity. A lot of possibility.",
      "A considered view of your people, supplies, and daily workflows.",
      `<span class="date-chip"
          >${getIcon("calendar")}${escapeHtml(getToday())}</span
        >${refreshButton}`,
    ) +
    `<section class="stats" aria-label="Workspace statistics">
      ${stats
        .map(
          ([label, value, glyph, foot]) =>
            `<article class="stat">
              <div class="stat-top">
                ${label}<span class="stat-icon">${getIcon(glyph)}</span>
              </div>
              <div class="stat-value">
                ${appState.loading ? '<span class="skeleton"></span>' : value}
              </div>
              <div class="stat-foot">
                ${appState.sampleMode ? "<span>Sample data</span> · " : ""}${foot}
              </div>
            </article>`,
        )
        .join("")}
    </section>` +
    `<div class="overview-grid">
      <section class="card">
        <div class="card-head">
          <div>
            <h2>Inventory snapshot</h2>
            <p>Current quantities across your materials</p>
          </div>
          <span class="pill neutral"
            >${isManager() ? (appState.sampleMode ? "Sample quantities" : "Live quantities") : "Manager only"}</span
          >
        </div>
        <div class="card-body">
          <div class="chart">
            ${
              largest.length && isManager()
                ? largest
                    .map(
                      (x) =>
                        `<div class="bar-line">
                          <span class="bar-name" title="${escapeHtml(x.name)}"
                            >${escapeHtml(x.name)}</span
                          >
                          <div class="bar-track">
                            <div
                              class="bar-fill"
                              style="width:${Math.max((Number(x.quantity) / max) * 100, 0)}%"
                            ></div>
                          </div>
                          <span class="bar-value"
                            >${formatQuantity(x.quantity)}
                            <small>${escapeHtml(x.unit)}</small></span
                          >
                        </div>`,
                    )
                    .join("")
                : renderEmptyMessage(
                    isManager()
                      ? "Make room for your materials"
                      : "Inventory is managed by your manager",
                    isManager()
                      ? "Add an item and receive supplies to see quantities here."
                      : "Your permitted workflows are available in the navigation.",
                  )
            }
          </div>
          <div class="chart-foot">
            <span class="legend"><i></i>Available quantity</span
            ><span
              >Units are labeled per item; bars do not indicate stock
              health.</span
            >
          </div>
        </div>
      </section>
      <section class="overview-hero">
        <div class="hero-orbit"></div>
        <div class="hero-icon">${getIcon("heart")}</div>
        <div>
          <div class="eyebrow">PEOPLE COME FIRST</div>
          <h2>Every detail.<br />Every patient.</h2>
          <p>Keep patient information connected, current, and easy to find.</p>
        </div>
        ${isLabStaff() ? `<button class="button" data-action="patient-new">Create patient profile ${getIcon("arrow")}</button>` : `<button class="button" data-action="password">Manage your password ${getIcon("arrow")}</button>`}
      </section>
    </div>` +
    `<section class="card">
      <div class="card-head">
        <div>
          <h2>Patient directory</h2>
          <p>A quick look at your most recently added records</p>
        </div>
        ${isLabStaff() ? '<button class="text-link" data-page="patients">View directory ' + getIcon("arrow") + "</button>" : '<span class="pill neutral">Laboratory staff only</span>'}
      </div>
      ${renderTable(["Patient", "Date of birth", "Phone", "Account", ""], isLabStaff() ? renderPatientRows([...appState.patients].sort((a, b) => b.id - a.id).slice(0, 4), true) : "", isLabStaff() ? "Your first patient starts here" : "Patient directory is restricted", isLabStaff() ? "Create a profile to begin building your directory." : "You can manage your own password and session.")}
      <div class="table-bottom">
        <span
          >${isLabStaff() ? appState.patients.length + " patient profiles" : "Access follows your account role"}</span
        ><span>Information from the CLMS API</span>
      </div>
    </section>`
  );
}

function getPatientsHtml(refreshButton) {
  return (
    renderHeading(
      "People, at the heart of it.",
      "Create, view, and update patient profiles in one place.",
      refreshButton + renderButton("patient-new", "New patient"),
      "PATIENT DIRECTORY",
    ) +
    `<section class="card">
      ${renderSearchBox("Search patients", "Profiles and optional linked accounts")}${renderTable(["Patient", "Date of birth", "Phone", "Insurance", "Account", "Actions"], renderPatientRows(filterRecords(appState.patients)), "No patients found", "Create a patient profile or try a different search.")}
      <div class="table-bottom">
        <span>${appState.patients.length} total profiles</span
        ><span>Test results and soft deletion are on Patient records</span>
      </div>
    </section>`
  );
}

function getInventoryHtml(refreshButton) {
  const rows = filterRecords(appState.inventoryItems)
    .map(
      (item) =>
        `<tr>
          <td>
            <div class="person">
              <div class="avatar">${getIcon("box")}</div>
              <div>
                <strong>${escapeHtml(item.name)}</strong
                ><small>Material #${item.id}</small>
              </div>
            </div>
          </td>
          <td>${escapeHtml(item.unit)}</td>
          <td><strong>${formatQuantity(item.quantity)}</strong></td>
          <td>${formatDate(item.expiration_date)}</td>
          <td>${formatQuantity(item.max_quantity)}</td>
          <td>${renderAvailability(item.id)}</td>
          <td>
            <div class="row-actions">
              <button data-action="receive" data-id="${item.id}">Receive</button
              ><button data-action="remove" data-id="${item.id}">Remove</button
              ><button data-action="history" data-id="${item.id}">History</button>
              <button data-action="order" data-id="${item.id}">Order supplies</button>
            </div>
          </td>
        </tr>`,
    )
    .join("");
  return (
    renderHeading(
      "A place for every material.",
      "Receive supplies, adjust quantities, and follow removal history.",
      refreshButton + renderButton("item-new", "New material"),
      "INVENTORY",
    ) +
    `<section class="card">
      ${renderSearchBox("Search materials", "Availability includes stock and expiry")}${renderTable(["Material", "Unit", "Quantity", "Expires", "Capacity", "Availability", "Actions"], rows, "Your inventory is ready to grow", "Create a material, then receive your first delivery.")}
      <div class="table-bottom">
        <span>${appState.inventoryItems.length} inventory items</span
        ><span>Ordering records a request; receiving changes stock</span>
      </div>
    </section>` + getSupplyOrdersHtml()
  );
}

function getTestsHtml(refreshButton) {
  const rows = appState.testRuns
    .map(
      (run) =>
        `<tr>
          <td>
            <div class="person">
              <div class="avatar">${getIcon("flask")}</div>
              <div>
                <strong>Run #${run.id}</strong
                ><small>Definition #${run.test_definition_id}</small>
              </div>
            </div>
          </td>
          <td>
            ${escapeHtml(appState.testDefinitions.find((definition) => definition.id === run.test_definition_id)?.name || "Definition #" + run.test_definition_id)}
          </td>
          <td>
            <span class="pill ${run.status === "pending" ? "pending" : ""}"
              >${escapeHtml(run.status)}</span
            >
          </td>
          <td>${formatDate(run.started_at)}</td>
          <td>
            <div class="row-actions">
              ${run.status === "pending" ? `<button data-action="run-start" data-id="${run.id}">Start run</button>` : `<button data-action="consumption" data-id="${run.id}">View usage</button>`}
            </div>
          </td>
        </tr>`,
    )
    .join("");
  return (
    renderHeading(
      "Turn materials into momentum.",
      "Define an assay, create a run, and track the materials it uses.",
      refreshButton +
        renderButton("definition-new", "Define assay", "plus", true) +
        renderButton("run-new", "New run"),
      "TEST WORKFLOWS",
    ) +
    `<section class="card">
      <div class="table-tools">
        <div>
          <h3>Test runs</h3>
          <p class="muted" style="font-size:10px;margin-top:5px">
            All test runs recorded in the system
          </p>
        </div>
        <form id="find-run" class="inline-form">
          <label class="muted" style="font-size:10px" for="run-id"
            >Open run</label
          ><input
            id="run-id"
            name="id"
            type="number"
            min="1"
            placeholder="Run ID"
            aria-label="Run ID"
            required
          /><button class="button secondary small" type="submit">Open</button>
        </form>
      </div>
      ${renderTable(["Run", "Assay", "Status", "Started", "Actions"], rows, "Ready when you are", "Define an assay with its material requirements, then create a run.")}
      <div class="table-bottom">
        <span>${appState.testRuns.length} test runs</span
        ><span>Starting a run deducts its required materials once</span>
      </div>
    </section>`
  );
}

function getTeamHtml(refreshButton) {
  const staff = filterRecords(appState.staffMembers)
    .map(
      (record) =>
        `<tr>
          <td>
            <div class="person">
              <div class="avatar">${getInitials(record.name)}</div>
              <div>
                <strong>${escapeHtml(record.name)}</strong
                ><small>Staff #${record.id}</small>
              </div>
            </div>
          </td>
          <td>${escapeHtml(record.user_account.email)}</td>
          <td>
            <span class="pill neutral">${escapeHtml(record.user_account.role)}</span>
          </td>
          <td>${escapeHtml(record.phone_number)}</td>
          <td>#${record.user_account.id}</td>
        </tr>`,
    )
    .join("");
  const accounts = appState.accounts
    .map(
      (record) =>
        `<tr>
          <td>${escapeHtml(record.email)}</td>
          <td><span class="pill neutral">${escapeHtml(record.role)}</span></td>
          <td>#${record.id}</td>
          <td>
            <div class="row-actions">
              <button data-action="unlock" data-id="${record.id}">
                Unlock account
              </button>
            </div>
          </td>
        </tr>`,
    )
    .join("");
  return (
    renderHeading(
      "Good work starts with a good team.",
      "Create staff credentials and help people regain access.",
      refreshButton + renderButton("staff-new", "New staff member"),
      "TEAM & ACCESS",
    ) +
    `<section class="card" style="margin-bottom:22px">
        ${renderSearchBox("Search team members", "Manager-controlled staff accounts")}${renderTable(["Staff member", "Email", "Role", "Phone", "Account ID"], staff, "Your team belongs here", "Create a staff profile with a temporary password.")}
      </section>
      <section class="card">
        <div class="card-head" style="padding-bottom:20px">
          <div>
            <h2>Login accounts</h2>
            <p>
              Unlocking resets failed attempts and revokes existing sessions.
              Account lock state is not exposed by the API.
            </p>
          </div>
          <button class="text-link" data-action="account-new">
            Create standalone account ${getIcon("plus")}
          </button>
        </div>
        ${renderTable(["Email", "Role", "Account ID", "Recovery"], accounts)}
      </section>`
  );
}

// Choose a screen, then replace the content inside <main>.
function renderPage() {
  const main = document.getElementById("main");
  if (!main) return;
  const refreshButton = `<button
    class="icon-button"
    data-action="refresh"
    aria-label="Refresh data"
    title="Refresh data"
    ${appState.loading ? "disabled" : ""}
  >
    ${getIcon("refresh")}
  </button>`;
  let pageHtml = "";
  switch (appState.currentPage) {
    case "overview":
      pageHtml = getOverviewHtml(refreshButton);
      break;
    case "patients":
      pageHtml = getPatientsHtml(refreshButton);
      break;
    case "records":
      pageHtml = getPatientRecordsHtml(refreshButton);
      break;
    case "inventory":
      pageHtml = getInventoryHtml(refreshButton);
      break;
    case "tests":
      pageHtml = getTestsHtml(refreshButton);
      break;
    case "purchases":
      pageHtml = getPurchasesHtml();
      break;
    case "clinical":
      pageHtml = getClinicalHtml();
      break;
    case "reporting":
      pageHtml = getReportingHtml();
      break;
    case "operations":
      pageHtml = getOperationsHtml();
      break;
    case "access":
      pageHtml = getTeamHtml(refreshButton);
      break;
  }
  main.innerHTML =
    pageHtml +
    `<footer class="workspace-foot">
      <span>${getIcon("shield")}Access follows your laboratory role</span
      ><span>CLMS · A little more clarity, every day.</span>
    </footer>`;
}
