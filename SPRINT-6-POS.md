# Sprint 6 Point of Sale Code Guide

The CLMS records a simulated test purchase with one or more existing test runs, a typed customer signature, and a cash, debit, or credit label. One printable receipt covers the whole purchase. A simulated purchase is stored separately from the staff-entered receipts used by Sprint 5 Financial Reports.

| Jira story | Requirement | Implementation |
| --- | --- | --- |
| SXFT2-13 Process Purchases | §6.6.1 | Staff enter run IDs and prices in the POS cart. The API checks the runs and saves the entire purchase in one transaction. |
| SXFT2-15 Record Customer Signature | §6.6.2 | The customer types a name and confirms the whole cart. The server requires both values. The purchase stores the typed name alongside the signed test and specimen items. |
| SXFT2-18 Generate Receipt | §6.6.3 | A saved receipt lists the test runs, specimen numbers available at checkout, prices, total, timestamp, and method. Staff can reopen it by number and use the browser to print or save it as PDF. |
| SXFT2-21 Accept Multiple Payment Types | §6.6.4 | Cash, debit, and credit are validated method labels. The classroom flow collects no card details and connects to no payment processor. |

## How the code connects

1. **Open the form.** [`pages.js`](frontend/public/js/pages.js) uses `getPurchasesHtml()` in [`purchases.js`](frontend/public/js/purchases.js) to draw **Point of sale**. [`state.js`](frontend/public/js/state.js) makes it available to signed-in laboratory staff in the live workspace. [`app.js`](frontend/public/app.js) dispatches the buttons through `handleAction()`. `openPurchaseForm()` creates a request ID and adds the first line with `addPurchaseLine()`.
2. **Look up the test.** `checkPurchaseLine()` calls `GET /api/purchases/runs/{run_id}` through [`sendRequest()`](frontend/public/js/api.js). [`purchase_service.py`](backend/app/services/purchase_service.py) uses `purchase_runs()` to join the run to its test definition and available specimen. `get_purchase_run()` rejects an unknown run or one with a saved POS receipt. Changing the cart clears the signature confirmation.
3. **Save the signed purchase.** The submit callback sends the method, typed signature, confirmation, and item prices to `POST /api/purchases/`. [`routers/purchases.py`](backend/app/routers/purchases.py) checks the staff role and validates the method, signature, unique run IDs, and 1–30 items with positive USD prices of up to two decimal places. The service locks the selected runs in order, checks for a prior purchase, rejects carts linked to different patients, and commits a `TestPurchase` and its `TestPurchaseItem` rows together. It snapshots the test names and available specimen numbers. The browser keeps one request ID for the open form. A retry with that ID, the same staff account, signature, method, run IDs and prices returns the saved receipt. A conflicting purchase returns HTTP 409. The standard migration creates both tables.
4. **Show and print the receipt.** `receipt_data()` adds up saved decimal amounts and sends the line items back without the signature name. `showPurchaseReceipt()` renders the receipt. **Open receipt** calls `GET /api/purchases/{purchase_id}`, which is available to the staff member who recorded it or a manager. **Print receipt** calls `window.print()`. The print stylesheet displays just the receipt.
5. **Record the audit event.** `identify_resource()` attaches the purchase ID to the request's staged audit metadata before commit. The Sprint 5 audit listener saves that event in the same transaction. The signature stays in the purchase record and is excluded from the audit event, receipt response, and request inspector.

## Demo

1. As manager, enter a physician order for a fictional patient with two different test definitions and keep both run IDs. As collector, use **Clinical workflow → Collect specimen** on a run before checkout to include its specimen number on the receipt.
2. Sign in as laboratory staff. Open **Point of sale → New purchase** and look up each run. Enter a price for each line, select Cash, Debit, or Credit, then type a demo customer name and confirm the signature.
3. Record the simulated purchase. Check that the receipt includes both lines and adds their prices correctly. Print it or save it as a PDF. Close it and use **Open receipt** to retrieve the same record.
4. As a manager, check **Reports & audit → Audit log** for the purchase ID. Sprint 5 financial totals reflect only the existing external-payment ledger.

[Checkout tests](backend/tests/test_purchases.py) cover all three method labels, multi-item totals, required signatures, receipt access, replay, audit events, and invalid carts.
