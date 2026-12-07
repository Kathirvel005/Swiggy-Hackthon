import { test, expect } from "@playwright/test";

test("End-to-end collaborative group ordering across two separate browser sessions", async ({
  browser,
}) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const pageA = await contextA.newPage();
  const pageB = await contextB.newPage();

  // 1. Session A logs in as Arjun (Group Admin)
  await pageA.goto("/login");
  await pageA.fill('input[type="email"]', "arjun@groupbite.in");
  await pageA.fill('input[type="password"]', "Student@123");
  await pageA.click('button[type="submit"]');
  await pageA.waitForURL("**/dashboard");
  await expect(pageA.getByText(/Welcome back, Arjun/i)).toBeVisible();

  // 2. Session A creates a new group
  await pageA.goto("/groups?action=create");
  await pageA.fill('input[placeholder*="Midnight Feast"]', "E2E Hostel Feast");
  await pageA.click('button:has-text("Create Group & Generate Invite Code")');
  await pageA.waitForURL("**/group/**");

  // Extract invitation code from UI ("Code: XXXXXXXX")
  const codeButton = pageA.locator('button:has-text("Code:")');
  await expect(codeButton).toBeVisible();
  const codeText = (await codeButton.innerText()).replace("Code:", "").trim();
  expect(codeText.length).toBeGreaterThanOrEqual(6);

  // 3. Session B logs in as Priya (Student)
  await pageB.goto("/login");
  await pageB.fill('input[type="email"]', "priya@groupbite.in");
  await pageB.fill('input[type="password"]', "Student@123");
  await pageB.click('button[type="submit"]');
  await pageB.waitForURL("**/dashboard");

  // 4. Session B joins the group via invitation code
  await pageB.goto("/groups?action=join");
  await pageB.fill('input[placeholder*="CAMPUS24"]', codeText);
  await pageB.click('button:has-text("Join Group Room")');
  await pageB.waitForURL("**/group/**");
  await expect(pageB.getByText("E2E Hostel Feast")).toBeVisible();

  // Ensure Session B's WebSocket is live
  await expect(pageB.getByText("Live WebSocket Sync")).toBeVisible({ timeout: 10000 });

  // 5. Session A adds a food item to personal cart
  const firstAddBtnA = pageA.locator('button:has-text("Add")').first();
  await firstAddBtnA.click();

  // 6. Session B sees the shared cart update automatically in real time (no reload!)
  await expect(pageB.getByText("1 items")).toBeVisible({ timeout: 10000 });

  // 7. Session B also adds a food item
  const addButtonsB = pageB.locator('button:has-text("Add")');
  await addButtonsB.nth(1).click();
  await expect(pageA.getByText("2 items")).toBeVisible({ timeout: 10000 });

  // 8. Session A runs AI Budget Optimization
  await pageA.click('button:has-text("Optimize Group Order")');
  await expect(pageA.getByText("Cheapest Combination")).toBeVisible({ timeout: 15000 });

  // 9. Session A navigates to Checkout & calculates individual bills
  await pageA.click('button:has-text("Review Split & Checkout")');
  await pageA.waitForURL("**/checkout**");
  await expect(pageA.getByText("Individual Bill Breakdown")).toBeVisible();

  // 10. Complete simulated checkout and verify order tracking
  await pageA.click('button:has-text("Confirm Group Order & Pay My Share")');
  await pageA.waitForURL("**/orders**");
  await expect(pageA.getByText(/Order GB-/i)).toBeVisible({ timeout: 10000 });
  await expect(pageA.getByText("Group Order Confirmed").first()).toBeVisible();

  await contextA.close();
  await contextB.close();
});

test("BiteBot AI, Restaurants, Admin Console, and Mobile responsiveness", async ({
  browser,
}) => {
  const mobileCtx = await browser.newContext({
    viewport: { width: 390, height: 844 },
  });
  const page = await mobileCtx.newPage();

  // Landing page on mobile
  await page.goto("/");
  await expect(page.getByText("Group Food Ordering Made Smarter.")).toBeVisible();

  // Login as Platform Admin
  await page.goto("/login");
  await page.fill('input[type="email"]', "admin@groupbite.in");
  await page.fill('input[type="password"]', "Admin@123");
  await page.click('button[type="submit"]');
  await page.waitForURL("**/dashboard");

  // Visit Restaurants discovery
  await page.goto("/restaurants");
  await expect(page.getByText("Spice Route Biryani House (Sample)")).toBeVisible({ timeout: 10000 });

  // Visit BiteBot AI
  await page.goto("/ai-assistant");
  await page.fill(
    'input[placeholder*="Ask BiteBot"]',
    "We are five college students with a ₹1,000 budget. Two members are vegetarian. Suggest a group order."
  );
  await page.click('button:has-text("Send")');
  await expect(page.getByText(/Deterministic Python Fallback Mode/i).nth(1)).toBeVisible({
    timeout: 15000,
  });

  // Visit Admin Console
  await page.goto("/admin");
  await expect(page.getByText("Platform Admin Console")).toBeVisible();
  await expect(page.getByText("User Management")).toBeVisible({ timeout: 10000 });

  await mobileCtx.close();
});

