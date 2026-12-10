// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the shared browser forms and submit handlers.

// Forms are grouped by feature. Their submit functions send data to the API.
// showDialog() in helpers.js supplies the shared dialog layout.
// Use the same form for a new patient or an existing patient.
function openPatientForm(patient = null) {
  const patientData = patient || {};
  const editing = patient !== null;
  let loginFields = "";

  if (!editing) {
    loginFields = ` <label class="checkbox"
        ><input type="checkbox" id="linked-login" />Create a patient login
        too</label
      >
      <div id="linked-fields" hidden>
        <div class="form-grid">
          ${createInput("login_email", "Login email", "email")}
          ${createInput("login_password", "Temporary password", "password")}
        </div>
        <p class="note">
          The patient must change this password at their first sign-in.
        </p>
      </div>`;
  }

  const fields = ` <div class="form-grid">
      ${createInput("name", "Full name", "text", patientData.name, true)}
      ${createInput("date_of_birth", "Date of birth", "date", patientData.date_of_birth, true)}
      <div class="full">
        ${createInput("address", "Address", "text", patientData.address, true)}
      </div>
      ${createInput("phone_number", "Phone number", "tel", patientData.phone_number, true)}
      ${createInput("email", "Email address", "email", patientData.email)}
      ${createInput("insurance_provider", "Insurance provider", "text", patientData.insurance_provider)}
      ${createInput("insurance_policy", "Policy number", "text", patientData.insurance_policy)}
    </div>
    ${loginFields}
    ${renderFormButtons(editing ? "Update patient" : "Create patient")}`;

  showDialog(
    editing ? "A little update." : "Let’s meet your patient.",
    editing
      ? "Update the details that keep care connected."
      : "Create a profile with the information that matters.",
    fields,
    savePatient,
    true,
  );

  // The submit handler reads this ID to decide between POST and PATCH.
  document.getElementById("modal-form").dataset.patientId = editing
    ? patient.id
    : "";
}

async function savePatient(form) {
  const patient = {
    name: form.elements.name.value,
    date_of_birth: form.elements.date_of_birth.value,
    address: form.elements.address.value,
    phone_number: form.elements.phone_number.value,
    email: form.elements.email.value || null,
    insurance_provider: form.elements.insurance_provider.value || null,
    insurance_policy: form.elements.insurance_policy.value || null,
  };

  const loginCheckbox = document.getElementById("linked-login");
  if (loginCheckbox && loginCheckbox.checked) {
    patient.user_account = {
      email: form.elements.login_email.value,
      password: form.elements.login_password.value,
      role: "patient",
    };
  }

  const patientId = form.dataset.patientId;
  if (patientId) {
    await sendRequest("PATCH", "/api/patients/" + patientId, patient);
  } else {
    await sendRequest("POST", "/api/patients/", patient);
  }
  closeDialog();
  showMessage(
    patientId ? "Patient information updated." : "Patient profile created.",
  );
  await refreshPageData();
}

function rememberTestRun(run) {
  // Replace an existing copy, then put this run at the top of the list.
  appState.testRuns = appState.testRuns.filter(
    (existingRun) => existingRun.id !== run.id,
  );
  appState.testRuns.unshift(run);
}

async function openRecordDetails(kind, id) {
  if (kind === "patient-view") {
    const patient = await sendRequest("GET", `/api/patients/${id}`);
    showDialog(
      escapeHtml(patient.name),
      `Patient #${patient.id}`,
      `<div class="form-grid">
          ${[
            ["Date of birth", formatDate(patient.date_of_birth)],
            ["Phone", patient.phone_number],
            ["Address", patient.address],
            ["Email", patient.email],
            ["Insurance provider", patient.insurance_provider],
            ["Policy number", patient.insurance_policy],
            [
              "Linked account",
              patient.user_account
                ? `${patient.user_account.email} · #${patient.user_account.id}`
                : "Profile only",
            ],
          ]
            .map(
              ([k, v]) =>
                `<div class="field">
                  <label>${k}</label>
                  <p style="font-size:12px;overflow-wrap:anywhere">
                    ${escapeHtml(v || "—")}
                  </p>
                </div>`,
            )
            .join("")}
        </div>
        <div class="form-footer">
          <button class="button" data-action="patient-edit" data-id="${patient.id}">
            ${getIcon("edit")}Edit patient
          </button>
        </div>`,
    );
  } else if (kind === "history") {
    const records = await sendRequest(
        "GET",
        `/api/inventory/${id}/transactions`,
      ),
      item = appState.inventoryItems.find((item) => item.id === id);
    showDialog(
      "Every adjustment has a story.",
      escapeHtml(item?.name || "Material #" + id) + " · Recorded removals",
      renderTable(
        ["Removed", "Quantity", "Reason", "Manager"],
        records
          .map(
            (record) =>
              `<tr>
                <td>${formatDate(record.created_at)}</td>
                <td>${formatQuantity(record.quantity)}</td>
                <td style="white-space:normal;min-width:180px">
                  ${escapeHtml(record.reason)}
                </td>
                <td>#${record.user_id}</td>
              </tr>`,
          )
          .join(""),
        "No removals recorded",
        "Received supplies and test consumption are not included in this history.",
      ),
      null,
      true,
    );
  } else {
    const rows = await sendRequest(
      "GET",
      `/api/lab-tests/runs/${id}/consumption`,
    );
    showDialog(
      "Materials, accounted for.",
      `Run #${id} · Recorded consumption`,
      renderTable(
        ["Material", "Quantity", "Recorded"],
        rows
          .map(
            (record) =>
              `<tr>
                <td>
                  ${escapeHtml(appState.inventoryItems.find((item) => item.id === record.inventory_item_id)?.name || "Material #" + record.inventory_item_id)}
                </td>
                <td>
                  ${formatQuantity(record.quantity)}
                  ${escapeHtml(appState.inventoryItems.find((item) => item.id === record.inventory_item_id)?.unit || "")}
                </td>
                <td>${formatDate(record.created_at)}</td>
              </tr>`,
          )
          .join(""),
        "No material usage yet",
        "Materials are deducted when this run starts.",
      ),
    );
  }
}
function openPasswordForm(required = false) {
  showDialog(
    required
      ? "Make this workspace yours."
      : "A fresh start for your password.",
    required
      ? "Replace your temporary password before continuing."
      : "Changing your password signs out all of your sessions.",
    `${required ? '<p class="note">Your account is ready. Choose a different password with at least 8 characters, up to 72 UTF-8 bytes.</p>' : ""}<div class="field"><label for="current-password">Current password</label><input id="current-password" type="password" name="current_password" autocomplete="current-password" required></div>${createInput("password", "New password", "password", "", true)}${createInput("confirm", "Confirm new password", "password", "", true)}${required ? '<div class="form-footer"><button type="button" class="button secondary" data-action="logout">Sign out</button><button type="submit" class="button">Update password</button></div>' : renderFormButtons("Update password")}`,
    async (form) => {
      const data = Object.fromEntries(new FormData(form));
      if (data.password !== data.confirm)
        throw new Error("The new passwords do not match.");
      await sendRequest("POST", "/api/auth/change-password", {
        current_password: data.current_password,
        password: data.password,
      });
      resetSession();
      renderLogin();
      showMessage("Password updated. Sign in again with your new password.");
    },
    false,
    required,
  );
}
function openRequestHistory() {
  previouslyFocusedElement = document.activeElement;
  app.inert = true;
  overlay.innerHTML = `<div class="overlay" data-dismiss="true">
    <section
      class="drawer"
      role="dialog"
      aria-modal="true"
      aria-labelledby="activity-title"
    >
      <div class="modal-head">
        <div>
          <h2 id="activity-title">Request activity</h2>
          <p>Follow the last 40 requests. Passwords and tokens are redacted.</p>
        </div>
        <button
          class="icon-button"
          data-action="close"
          aria-label="Close request activity"
        >
          ${getIcon("close")}
        </button>
      </div>
      <div class="drawer-list">
        ${
          appState.requestHistory.length
            ? appState.requestHistory
                .map(
                  (r) =>
                    `<details class="request">
                      <summary>
                        <span class="method">${r.method}</span
                        ><strong>${escapeHtml(r.path)}</strong
                        ><span
                          class="code ${r.status >= 400 || !r.status ? "bad" : ""}"
                          >${r.status || "Network error"}</span
                        >
                      </summary>
                      <div class="request-meta">
                        ${r.time} · ${r.ms} ms${r.sample ? " · SIMULATED" : ""}
                      </div>
                      ${
                        r.body !== undefined
                          ? `<div class="eyebrow">REQUEST</div>
                              <pre>
${escapeHtml(JSON.stringify(r.body, null, 2))}</pre>`
                          : ""
                      }
                      <div class="eyebrow">RESPONSE</div>
                      <pre>
${escapeHtml(JSON.stringify(r.data ?? "No content", null, 2))}</pre>
                    </details>`,
                )
                .join("")
            : renderEmptyMessage(
                "A clean slate",
                "Your requests will appear here.",
              )
        }
      </div>
    </section>
  </div>`;
  findElement("button", overlay)?.focus();
}
function createMaterialRow() {
  return `<div class="material">
    <select name="material" aria-label="Required material" required>
      <option value="">Select material</option>
      ${appState.inventoryItems.map((x) => `<option value="${x.id}">${escapeHtml(x.name)} (${escapeHtml(x.unit)})</option>`).join("")}</select
    ><input
      name="quantity"
      type="number"
      min="0.001"
      max="999999999.999"
      step="0.001"
      placeholder="Quantity"
      aria-label="Required quantity"
      required
    /><button
      type="button"
      class="icon-button"
      data-action="material-remove"
      aria-label="Remove material"
    >
      ${getIcon("close")}
    </button>
  </div>`;
}

// Inventory forms
function openMaterialForm() {
  const fields =
    createInput("name", "Material name", "text", "", true, 'maxlength="100"') +
    createInput(
      "unit",
      "Unit of measurement",
      "text",
      "",
      true,
      'placeholder="e.g. mL, kits, units" maxlength="20"',
    ) +
    createInput("max_quantity", "Maximum stock quantity", "number", 100, true, 'min="1" step="1" max="2147483647"') +
    createInput("expiration_date", "Expiration date", "date") +
    renderFormButtons("Create material");
  showDialog(
    "Meet your next material.",
    "Create the item first, then receive its supplies.",
    fields,
    saveMaterial,
  );
}

async function saveMaterial(form) {
  const material = {
    name: form.elements.name.value,
    unit: form.elements.unit.value,
    max_quantity: Number(form.elements.max_quantity.value),
    expiration_date: form.elements.expiration_date.value || null,
  };
  await sendRequest("POST", "/api/inventory/", material);
  closeDialog();
  showMessage("Material created. You can now receive supplies.");
  await refreshPageData();
}

function openInventoryForm(itemId, action) {
  const item = appState.inventoryItems.find((item) => item.id === itemId);
  const receivingSupplies = action === "receive";
  let fields = createInput(
    "quantity",
    "Quantity (" + escapeHtml(item.unit) + ")",
    "number",
    "",
    true,
    'min="0.001" max="999999999.999" step="0.001"',
  );
  if (!receivingSupplies) {
    fields += `<div class="field">
      <label for="reason">Reason for removal *</label>
      <textarea
        id="reason"
        name="reason"
        maxlength="500"
        placeholder="e.g. damaged packaging"
        required
      ></textarea>
    </div>`;
  }
  if (receivingSupplies) {
    const remainingCapacity = Math.max(
      0,
      Number(item.max_quantity) - Number(item.quantity),
    );

    fields += `<p class="note">
      Maximum stock quantity: ${formatQuantity(item.max_quantity)} ${escapeHtml(item.unit)}.
      Remaining capacity: ${formatQuantity(remainingCapacity)} ${escapeHtml(item.unit)}.
    </p>`;

    fields += createInput("expiration_date", "Expiration date (optional replacement)", "date");
    fields += '<p class="note">Leave the date blank to keep the existing expiry. This item has one expiry date, not separate lots.</p>';
  }
  fields += renderFormButtons(
    receivingSupplies ? "Receive supplies" : "Remove quantity",
  );

  showDialog(
    receivingSupplies ? "A fresh delivery." : "Make an adjustment.",
    escapeHtml(item.name) +
      " · " +
      formatQuantity(item.quantity) +
      " " +
      escapeHtml(item.unit) +
      " available",
    fields,
    async function saveInventoryChange(form) {
      const change = { quantity: form.elements.quantity.value };
      if (!receivingSupplies) change.reason = form.elements.reason.value;
      if (receivingSupplies && form.elements.expiration_date.value) {
        change.expiration_date = form.elements.expiration_date.value;
      }
      await sendRequest(
        "POST",
        "/api/inventory/" + itemId + "/" + action,
        change,
      );
      closeDialog();
      showMessage(
        receivingSupplies
          ? "Supplies received. Inventory updated."
          : "Quantity removed and reason recorded.",
      );
      await refreshPageData();
    },
  );
}

// Staff and account forms
function openStaffForm(standaloneAccount) {
  const roles = laboratoryRoles.slice();
  if (standaloneAccount) roles.push("patient", "provider");

  let profileFields = "";
  if (!standaloneAccount) {
    profileFields =
      createInput("name", "Full name", "text", "", true) +
      createInput("date_of_birth", "Date of birth", "date", "", true) +
      createInput("phone_number", "Phone number", "tel", "", true);
  }
  let roleOptions = "";
  for (const role of roles) {
    roleOptions += `<option value="${role}" ${role === "technician" ? "selected" : ""}>${role}</option>`;
  }
  const fields = `<div class="form-grid">
      ${profileFields} ${createInput("email", "Work email", "email", "", true)}
      ${createInput("password", "Temporary password", "password", "", true)}
      <div class="field">
        <label for="role">Role *</label
        ><select id="role" name="role">
          ${roleOptions}
        </select>
      </div>
    </div>
    <p class="note">
      The new user must change their temporary password before accessing
      protected functions.
    </p>
    ${renderFormButtons("Create account")}`;

  showDialog(
    standaloneAccount
      ? "An account, ready to connect."
      : "Welcome someone new.",
    standaloneAccount
      ? "Create credentials without a staff or patient profile."
      : "Create a staff profile and its login in one step.",
    fields,
    async function saveStaffAccount(form) {
      const account = {
        email: form.elements.email.value,
        password: form.elements.password.value,
        role: form.elements.role.value,
      };
      if (standaloneAccount) {
        await sendRequest("POST", "/api/accounts/", account);
      } else {
        const staff = {
          name: form.elements.name.value,
          date_of_birth: form.elements.date_of_birth.value,
          phone_number: form.elements.phone_number.value,
          user_account: account,
        };
        await sendRequest("POST", "/api/staff/", staff);
      }
      closeDialog();
      showMessage("Account created.");
      await refreshPageData();
    },
    true,
  );
}

function openUnlockForm(accountId) {
  const account = appState.accounts.find((account) => account.id === accountId);
  const fields = `<p class="note">
      Reset failed sign-in attempts for account #${accountId}. Any remaining
      sessions will be revoked. Their password stays the same.
    </p>
    ${renderFormButtons("Unlock account")}`;
  showDialog(
    "Help them get back in.",
    escapeHtml(account.email),
    fields,
    async function unlockAccount() {
      await sendRequest("POST", "/api/accounts/" + accountId + "/unlock");
      closeDialog();
      showMessage("Account unlocked. The user can sign in again.");
    },
  );
}

// Assay and test-run forms
function openAssayForm() {
  if (appState.inventoryItems.length === 0) {
    showMessage("Add inventory materials before defining an assay.", true);
    return;
  }
  const fields = `${createInput("name", "Assay name", "text", "", true)}
    <div class="material-label">Required materials</div>
    <div id="materials">${createMaterialRow()}</div>
    <button
      type="button"
      class="button secondary small"
      data-action="material-add"
    >
      ${getIcon("plus")}Add material
    </button>
    ${renderFormButtons("Create definition")}`;
  showDialog(
    "Define the details.",
    "Choose the materials one run of this assay will consume.",
    fields,
    saveAssay,
  );
}

async function saveAssay(form) {
  const materials = [];
  const selectedIds = [];
  for (const row of form.querySelectorAll(".material")) {
    const itemId = Number(row.querySelector("select").value);
    if (selectedIds.includes(itemId))
      throw new Error("List each material only once.");
    selectedIds.push(itemId);
    materials.push({
      inventory_item_id: itemId,
      quantity: row.querySelector("input").value,
    });
  }
  const definition = { name: form.elements.name.value, materials: materials };
  const result = await sendRequest(
    "POST",
    "/api/lab-tests/definitions",
    definition,
  );
  appState.testDefinitions.unshift(result);
  closeDialog();
  showMessage(
    "Assay definition #" + result.id + " created. Use it to create a run.",
  );
  renderPage();
}

function openNewRunForm() {
  let definitionId = "";
  let recentDefinitions = "";
  if (appState.testDefinitions.length > 0) {
    definitionId = appState.testDefinitions[0].id;
    recentDefinitions = '<p class="note">Available assay definitions: ';
    for (const definition of appState.testDefinitions) {
      recentDefinitions +=
        "#" + definition.id + " " + escapeHtml(definition.name) + " ";
    }
    recentDefinitions += "</p>";
  }
  const fields =
    createInput(
      "test_definition_id",
      "Assay definition ID",
      "number",
      definitionId,
      true,
      'min="1" step="1"',
    ) +
    recentDefinitions +
    renderFormButtons("Create run");
  showDialog(
    "Ready for a new run?",
    "Enter the ID of an available assay definition.",
    fields,
    saveNewRun,
  );
}

async function saveNewRun(form) {
  const request = {
    test_definition_id: Number(form.elements.test_definition_id.value),
  };
  const run = await sendRequest("POST", "/api/lab-tests/runs", request);
  rememberTestRun(run);
  closeDialog();
  renderPage();
  showMessage("Run #" + run.id + " is ready to start.");
}

function openStartRunForm(runId) {
  const fields = `<p class="note">
      Starting the run deducts all required materials from inventory.
      All required materials must be unexpired and have sufficient stock.
      If any material fails validation, the run will remain pending
      and no inventory will be deducted. A run can only start once.
    </p>
    ${renderFormButtons("Start run & consume materials")}`;
  showDialog(
    "Let’s get this run moving.",
    "Run #" + runId,
    fields,
    async function startRun() {
      const run = await sendRequest(
        "POST",
        "/api/lab-tests/runs/" + runId + "/start",
      );
      rememberTestRun(run);
      closeDialog();
      showMessage("Run #" + runId + " started. Materials recorded.");
      await refreshPageData();
    },
  );
}
