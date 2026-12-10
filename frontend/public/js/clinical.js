// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the browser dialogs for orders, specimens, and lab history.

function getClinicalHtml() {
  const collector = appState.currentUser.role === "collector";
  const orders = collector || isManager() || appState.currentUser.role === "technician";
  return renderHeading("Clinical workflow", "Enter physician orders, collect specimens, and review patient lab history.", "", "CLINICAL LAB")
    + `<section class="card"><div class="card-head"><div><h2>Clinical tools</h2></div>
      <div class="page-actions">
      ${orders ? renderButton("clinical-physicians", "Physician directory", "people") : ""}
      ${orders ? renderButton("clinical-order", "New physician order") : ""}
      ${orders ? renderButton("clinical-orders", "Find orders", "search", true) : ""}
      ${collector ? renderButton("clinical-sample", "Collect specimen") : ""}
      ${collector ? renderButton("clinical-barcode", "Issue barcode", "box", true) : ""}
      ${renderButton("clinical-history", "Patient lab history", "people", true)}
      ${isManager() ? renderButton("clinical-lab", "Laboratory profile", "grid", true) : ""}
      </div></div></section>`;
}

function clinicalId(name, label, required = true) {
  return createInput(name, label, "number", "", required, 'min="1" step="1"');
}

function showClinicalTable(title, subtitle, headers, rows, extra = "") {
  closeDialog();
  showDialog(title, subtitle, extra + renderTable(headers, reportTableRows(rows)), null, true);
}

async function openPhysicianDirectory() {
  const physicians = await sendRequest("GET", "/api/physicians/");
  const add = isManager() ? renderButton("clinical-add-physician", "Add physician") : "";
  showClinicalTable("Physician directory", "Use the physician ID when entering an order.",
    ["ID", "Name", "Clinic", "Phone"], physicians.map(p => [p.id, p.name, p.clinic, p.phone_number]), add);
}

function openPhysicianForm() {
  closeDialog();
  showDialog("Add physician", "", createInput("name", "Name", "text", "", true, 'maxlength="100"') +
    createInput("clinic", "Clinic", "text", "", false, 'maxlength="200"') +
    createInput("phone_number", "Phone", "tel", "", false, 'maxlength="30"') + renderFormButtons("Save physician"),
  async (form) => {
    await sendRequest("POST", "/api/physicians/", {
      name: form.elements.name.value, clinic: form.elements.clinic.value || null,
      phone_number: form.elements.phone_number.value || null,
    });
    await openPhysicianDirectory();
  });
}

function showClinicalOrders(orders) {
  // An order can create several runs. The run ID links each test to collection and checkout.
  const rows = orders.flatMap(order => order.items.map(item => [
    order.id, order.patient_id, order.physician_id, item.test_definition_id,
    item.test_run_id, reportTime(order.created_at),
  ]));
  showClinicalTable("Physician orders", "Use the run ID to collect a specimen or open the run.",
    ["Order", "Patient", "Physician", "Test definition", "Run", "Created (UTC)"], rows);
}

function openPhysicianOrderForm() {
  showDialog("New physician order", "Find test definition IDs under Test runs and physician IDs in the directory.",
    clinicalId("patient_id", "Patient ID") + clinicalId("physician_id", "Physician ID") +
    createInput("test_ids", "Test definition IDs, separated by commas", "text", "", true) +
    createInput("notes", "Order notes", "text", "", false, 'maxlength="1000"') +
    renderFormButtons("Create order"), async (form) => {
      const f = form.elements;
      const ids = f.test_ids.value.split(",").map(id => Number(id.trim()));
      if (ids.some(id => !Number.isSafeInteger(id) || id <= 0)) throw new Error("Enter positive test definition IDs separated by commas.");
      const order = await sendRequest("POST", "/api/physician-orders/", {
        patient_id: f.patient_id.valueAsNumber, physician_id: f.physician_id.valueAsNumber,
        test_definition_ids: ids, notes: f.notes.value || null,
      });
      showClinicalOrders([order]);
    });
}

function openFindOrders() {
  showDialog("Find physician orders", "", clinicalId("patient_id", "Patient ID") + renderFormButtons("Find orders"),
    async (form) => showClinicalOrders(await sendRequest("GET", "/api/physician-orders/?patient_id=" + form.elements.patient_id.valueAsNumber)));
}

function openSampleCollection() {
  showDialog("Collect specimen", "Use the patient and test run IDs from the order.",
    clinicalId("patient_id", "Patient ID") + clinicalId("test_run_id", "Test run ID") +
    '<div class="field"><label for="clinical-sample-type">Specimen type</label><select id="clinical-sample-type" name="sample_type">' +
    '<option value="blood">Blood</option><option value="urine">Urine</option><option value="tissue">Tissue</option></select></div>' +
    createInput("amount", "Amount", "number", "", true, 'min="0.001" max="999999999.999" step="0.001"') +
    createInput("units", "Unit", "text", "", true, 'maxlength="20"') + renderFormButtons("Save specimen"), async (form) => {
      const f = form.elements;
      const sample = await sendRequest("POST", "/api/samples/", {
        patient_id: f.patient_id.valueAsNumber, test_run_id: f.test_run_id.valueAsNumber,
        sample_type: f.sample_type.value, amount: f.amount.value, units: f.units.value,
      });
      showClinicalTable("Specimen collected", "Use the specimen ID to issue its barcode.",
        ["Specimen ID", "Run", "Type", "Barcode"], [[sample.id, sample.test_run_id, sample.sample_type, sample.barcode]]);
    });
}

function openBarcodeIssuance() {
  showDialog("Issue specimen barcode", "The server issues the barcode once. Download the PNG for printing.",
    clinicalId("sample_id", "Specimen ID") + renderFormButtons("Issue barcode"), async (form) => {
      const id = form.elements.sample_id.valueAsNumber;
      const blob = await sendRequest("POST", "/api/samples/" + id + "/barcode", undefined, true);
      const dataUrl = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(new Error("Could not open the barcode image."));
        reader.readAsDataURL(blob);
      });
      closeDialog();
      showDialog("Specimen barcode", "Save this image before closing.",
        `<p><img src="${escapeHtml(dataUrl)}" alt="Barcode for specimen ${id}"></p>
        <a class="button" href="${escapeHtml(dataUrl)}" download="specimen-${id}-barcode.png">Download PNG</a>`);
    });
}

function openPatientLabHistory() {
  showDialog("Patient lab history", "", clinicalId("patient_id", "Patient ID") + renderFormButtons("Open history"), async (form) => {
    const history = await sendRequest("GET", "/api/patients/" + form.elements.patient_id.valueAsNumber + "/lab-history");
    const records = renderTable(["Record", "Test", "Date", "Status", "Result"],
      reportTableRows(history.test_records.map(r => [r.id, r.test_type, r.test_date, r.status, r.result])), "No patient test records");
    const specimens = renderTable(["Specimen", "Barcode", "Run", "Test", "Run status"],
      reportTableRows(history.samples.map(s => [s.id, s.barcode, s.test_run_id, s.test_name, s.test_status])), "No specimens");
    closeDialog();
    showDialog("Patient lab history", "Patient #" + history.patient_id,
      "<h3>Specimens</h3>" + specimens + "<h3>Test records</h3>" + records, null, true);
  });
}

async function openLaboratoryProfile() {
  let profile = null;
  try {
    profile = await sendRequest("GET", "/api/laboratory/");
  } catch (error) {
    if (appState.requestHistory[0]?.status !== 404) throw error;
  }
  const fields = [["name", "Laboratory name", "text"], ["address", "Address", "text"],
    ["phone_number", "Phone", "tel"], ["email", "Email", "email"]];
  showDialog("Laboratory profile", "", fields.map(([name, label, type]) =>
    createInput(name, label, type, profile?.[name] ?? "", true)).join("") + renderFormButtons("Save profile"), async (form) => {
    await sendRequest(profile ? "PATCH" : "POST", "/api/laboratory/", Object.fromEntries(new FormData(form)));
    closeDialog();
    showMessage("Laboratory profile saved.");
  });
}
