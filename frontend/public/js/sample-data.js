// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the demo workspace data and simulated responses.

// Optional rehearsal mode. Its records stay in memory and never reach the API.
let sampleDB;
function startSampleMode() {
  resetSession();
  appState.sampleMode = true;
  appState.apiConnected = true;
  appState.currentPage = "overview";
  appState.requestHistory = [];
  const names = [
    "Amelia Bennett",
    "Oliver Chen",
    "Sofia Martinez",
    "Noah Williams",
    "Isabella Davis",
  ];
  sampleDB = {
    patients: names.map((name, i) => ({
      id: i + 1,
      name,
      date_of_birth: [
        "1988-04-16",
        "1993-08-22",
        "1975-11-03",
        "1997-02-19",
        "1982-06-12",
      ][i],
      address: `${120 + i} Sample Avenue`,
      phone_number: `520-555-010${i}`,
      email: name.toLowerCase().replace(" ", ".") + "@example.com",
      insurance_provider: [
        "Blue Cross",
        "Aetna",
        "Cigna",
        "Blue Cross",
        "United Healthcare",
      ][i],
      insurance_policy: `SAMPLE-${100 + i}`,
      user_account:
        i % 2 === 0
          ? {
              id: 20 + i,
              email: `sample.patient${i}@example.com`,
              role: "patient",
            }
          : null,
    })),
    items: [
      { id: 1, name: "Hematology reagent", unit: "mL", quantity: "420.000" },
      { id: 2, name: "Collection tubes", unit: "units", quantity: "285.000" },
      { id: 3, name: "Chemistry control", unit: "mL", quantity: "180.000" },
      { id: 4, name: "Immunoassay kits", unit: "kits", quantity: "96.000" },
      { id: 5, name: "Sterile swabs", unit: "units", quantity: "340.000" },
    ],
    accounts: [
      { id: 1, email: "alex.morgan@example.com", role: "manager" },
      { id: 2, email: "jordan.lee@example.com", role: "technician" },
      { id: 3, email: "casey.rivera@example.com", role: "collector" },
    ],
    staff: [
      {
        id: 1,
        name: "Alex Morgan",
        phone_number: "520-555-0190",
        user_account: {
          id: 1,
          email: "alex.morgan@example.com",
          role: "manager",
        },
      },
      {
        id: 2,
        name: "Jordan Lee",
        phone_number: "520-555-0191",
        user_account: {
          id: 2,
          email: "jordan.lee@example.com",
          role: "technician",
        },
      },
      {
        id: 3,
        name: "Casey Rivera",
        phone_number: "520-555-0192",
        user_account: {
          id: 3,
          email: "casey.rivera@example.com",
          role: "collector",
        },
      },
    ],
    history: [],
    records: [],
    orders: [],
    definitions: [
      {
        id: 1,
        name: "Complete blood count",
        materials: [
          { inventory_item_id: 1, quantity: 5 },
          { inventory_item_id: 2, quantity: 1 },
        ],
      },
    ],
    runs: [],
    usage: [],
  };
  for (const item of sampleDB.items) {
    item.max_quantity = 500;
    item.expiration_date = null;
  }
  sampleDB.accounts[0].notifications = [];
  appState.currentUser = sampleDB.accounts[0];
  appState.testDefinitions = structuredClone(sampleDB.definitions);
  renderWorkspace();
  refreshPageData();
}
function getSampleResponse(method, path, body = {}) {
  const ok = (data, status = 200) => ({ status, data: structuredClone(data) }),
    fail = (detail, status = 400) => ok({ detail }, status);
  const next = (rows) => Math.max(...rows.map((x) => x.id), 0) + 1;
  if (path === "/api/patient-records/" && method === "GET") {
    return ok(
      sampleDB.records
        .filter((record) => !record.is_deleted)
        .sort((a, b) => b.id - a.id),
    );
  }
  if (path === "/api/patient-records/" && method === "POST") {
    if (!sampleDB.patients.some((patient) => patient.id === body.patient_id)) return fail("Patient not found", 404);
    const record = {...body, id: next(sampleDB.records)};
    sampleDB.records.push(record);
    return ok(record, 201);
  }
  const recordMatch = path.match(/^\/api\/patient-records\/(\d+)$/);
  if (recordMatch) {
    const record = sampleDB.records.find((record) => record.id === Number(recordMatch[1]) && !record.is_deleted);
    if (!record) return fail("Patient record not found", 404);
    if (method === "DELETE") {record.is_deleted = true; return ok(null, 204);}
    if (method === "PATCH") Object.assign(record, body);
    return ok(record);
  }
  if (path === "/api/inventory/availability") {
    return ok(sampleDB.items.map((item) => {
      const expired = Boolean(item.expiration_date && item.expiration_date < new Date().toLocaleDateString("en-CA"));
      return {...item, is_expired: expired, is_available: Number(item.quantity) > 0 && !expired};
    }));
  }
  if (path === "/api/inventory/orders" && method === "POST") {
    if (!sampleDB.items.some((item) => item.id === body.inventory_item_id)) return fail("Inventory item not found", 404);
    const order = {...body, id: next(sampleDB.orders), status: "ordered", created_at: new Date().toISOString()};
    sampleDB.orders.push(order);
    return ok(order, 201);
  }
  if (path === "/api/auth/me") return ok(appState.currentUser);
  if (path === "/api/accounts/" + appState.currentUser.id && method === "GET") return ok(appState.currentUser);
  if (path === "/api/auth/change-password")
    return body.password === body.current_password
      ? fail("Choose a different password", 422)
      : ok(null, 204);
  if (path === "/api/auth/logout") return ok(null, 204);
  for (const [route, key] of [
    ["patients", "patients"],
    ["inventory", "items"],
    ["staff", "staff"],
    ["accounts", "accounts"],
  ]) {
    if (path === `/api/${route}/` && method === "GET") return ok(sampleDB[key]);
  }
  if (path === "/api/patients/" && method === "POST") {
    if (
      body.user_account &&
      sampleDB.accounts.some((x) => x.email === body.user_account.email)
    )
      return fail("An account with this email already exists", 409);
    const p = { ...body, id: next(sampleDB.patients), user_account: null };
    if (body.user_account) {
      p.user_account = {
        id: next(sampleDB.accounts),
        email: body.user_account.email,
        role: "patient",
      };
      sampleDB.accounts.push(p.user_account);
    }
    sampleDB.patients.push(p);
    return ok(p, 201);
  }
  let match = path.match(/^\/api\/patients\/(\d+)$/);
  if (match) {
    const patient = sampleDB.patients.find((x) => x.id === Number(match[1]));
    if (!patient) return fail("Patient not found", 404);
    if (method === "PATCH") Object.assign(patient, body);
    return ok(patient);
  }
  if (path === "/api/inventory/" && method === "POST") {
    const item = { ...body, id: next(sampleDB.items), quantity: "0.000" };
    sampleDB.items.push(item);
    return ok(item, 201);
  }
  match = path.match(
    /^\/api\/inventory\/(\d+)\/(receive|remove|transactions)$/,
  );
  if (match) {
    const item = sampleDB.items.find((x) => x.id === Number(match[1]));
    if (!item) return fail("Inventory item not found", 404);
    if (match[2] === "transactions")
      return ok(
        sampleDB.history.filter((x) => x.inventory_item_id === item.id),
      );
    const quantity = Number(body.quantity);
    const oldQuantity = Number(item.quantity);

    if (
      match[2] === "receive" &&
      (
        Math.round(oldQuantity * 1000) + Math.round(quantity * 1000) >
          Math.round(Number(item.max_quantity) * 1000) ||
        Math.round(oldQuantity * 1000) + Math.round(quantity * 1000) >
          999999999999
      )
    ) {
      return fail(
        "Received quantity would exceed the maximum stock quantity or inventory limit",
      );
    }

    if (match[2] === "remove" && Number(item.quantity) < quantity)
      return fail("Not enough stock for this removal");
    item.quantity = (
      Number(item.quantity) + (match[2] === "receive" ? quantity : -quantity)
    ).toFixed(3);
    if (body.expiration_date) item.expiration_date = body.expiration_date;
    if (match[2] === "remove" && oldQuantity >= item.max_quantity * 0.2 && Number(item.quantity) < item.max_quantity * 0.2) {
      appState.currentUser.notifications.push({msg: item.name + " is low on stock", notification_type: "low_inventory", created_at: new Date().toISOString()});
    }
    if (match[2] === "remove")
      sampleDB.history.unshift({
        id: next(sampleDB.history),
        inventory_item_id: item.id,
        quantity,
        reason: body.reason,
        user_id: appState.currentUser.id,
        created_at: new Date().toISOString(),
      });
    return ok(item);
  }
  if (["/api/staff/", "/api/accounts/"].includes(path) && method === "POST") {
    const account = path === "/api/staff/" ? body.user_account : body;
    if (sampleDB.accounts.some((x) => x.email === account.email))
      return fail("An account with this email already exists", 409);
    const created = {
      id: next(sampleDB.accounts),
      email: account.email,
      role: account.role,
    };
    sampleDB.accounts.push(created);
    if (path === "/api/accounts/") return ok(created, 201);
    const staff = {
      id: next(sampleDB.staff),
      name: body.name,
      date_of_birth: body.date_of_birth,
      phone_number: body.phone_number,
      user_account: created,
    };
    sampleDB.staff.push(staff);
    return ok(staff, 201);
  }
  if (path.match(/^\/api\/accounts\/\d+\/unlock$/))
    return ok(
      sampleDB.accounts.find((x) => x.id === Number(path.split("/")[3])),
    );
  if (path === "/api/lab-tests/definitions" && method === "GET") {
    return ok(
      [...sampleDB.definitions]
        .sort((a, b) => b.id - a.id)
        .map((definition) => ({
          id: definition.id,
          name: definition.name,
        })),
    );
  }

  if (path === "/api/lab-tests/definitions" && method === "POST") {
    const definition = { ...body, id: next(sampleDB.definitions) };
    sampleDB.definitions.push(definition);
    return ok({ id: definition.id, name: definition.name }, 201);
  }
  if (path === "/api/lab-tests/runs" && method === "GET") {
    return ok(
      [...sampleDB.runs].sort((a, b) => b.id - a.id),
    );
  }

  if (path === "/api/lab-tests/runs" && method === "POST") {
    if (!sampleDB.definitions.some((x) => x.id === body.test_definition_id))
      return fail("Test definition not found", 404);
    const run = {
      id: next(sampleDB.runs),
      test_definition_id: body.test_definition_id,
      status: "pending",
      started_at: null,
      started_by_user_id: null,
    };
    sampleDB.runs.push(run);
    return ok(run, 201);
  }
  match = path.match(
    /^\/api\/lab-tests\/runs\/(\d+)(?:\/(start|consumption))?$/,
  );
  if (match) {
    const run = sampleDB.runs.find((x) => x.id === Number(match[1]));
    if (!run) return fail("Test run not found", 404);
    if (match[2] === "consumption")
      return ok(sampleDB.usage.filter((x) => x.test_run_id === run.id));
    if (match[2] === "start") {
      if (run.status !== "pending")
        return fail("This test run has already started", 409);
      const materials = sampleDB.definitions.find(
        (x) => x.id === run.test_definition_id,
      ).materials;
      const expiredMaterial = materials.find((material) => {
        const item = sampleDB.items.find((item) => item.id === material.inventory_item_id);
        return item?.expiration_date && item.expiration_date < new Date().toLocaleDateString("en-CA");
      });
      if (expiredMaterial) return fail("Expired material is blocked from use");
      const insufficient = materials.find(
        (x) =>
          Number(
            sampleDB.items.find((i) => i.id === x.inventory_item_id)
              ?.quantity || 0,
          ) < Number(x.quantity),
      );
      if (insufficient)
        return fail(
          `Insufficient stock for inventory item ${insufficient.inventory_item_id}`,
        );
      for (const material of materials) {
        const item = sampleDB.items.find(
          (x) => x.id === material.inventory_item_id,
        );
        item.quantity = (
          Number(item.quantity) - Number(material.quantity)
        ).toFixed(3);
        sampleDB.usage.push({
          ...material,
          id: next(sampleDB.usage),
          test_run_id: run.id,
          created_at: new Date().toISOString(),
        });
      }
      Object.assign(run, {
        status: "started",
        started_at: new Date().toISOString(),
        started_by_user_id: appState.currentUser.id,
      });
    }
    return ok(run);
  }
  return fail("This endpoint is not simulated in sample mode.", 404);
}
