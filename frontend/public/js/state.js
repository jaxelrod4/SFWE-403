// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the browser session and workspace state.

// One object holds the current login, screen, and records loaded from the API.
// Live record lists are cached here and reloaded from the API when a page opens.
const appState = {
  accessToken: sessionStorage.getItem("clms.token"),
  currentUser: null,
  sampleMode: false,
  currentPage: "overview",
  apiConnected: null,
  loading: false,
  patients: [],
  inventoryItems: [],
  availability: [],
  patientRecords: [],
  supplyOrders: [],
  accounts: [],
  staffMembers: [],
  testDefinitions: [],
  testRuns: [],
  requestHistory: [],
  searchText: "",
};
const laboratoryRoles = ["manager", "collector", "technician", "cashier"];
let passwordChangeRequired =
  sessionStorage.getItem("clms.password-required") === "true";

function isManager() {
  return (
    appState.currentUser !== null && appState.currentUser.role === "manager"
  );
}
function isLabStaff() {
  return (
    appState.currentUser !== null &&
    laboratoryRoles.includes(appState.currentUser.role)
  );
}
function canAccess(page) {
  if (page === "overview") return true;
  if (page === "purchases") return !appState.sampleMode && isLabStaff();
  if (page === "clinical") return !appState.sampleMode && isLabStaff();
  if (page === "reporting") return !appState.sampleMode && isLabStaff();
  if (page === "operations") {
    return !appState.sampleMode && (isManager() || appState.currentUser?.role === "technician");
  }
  if (page === "patients" || page === "records") return isLabStaff();
  return isManager();
}
