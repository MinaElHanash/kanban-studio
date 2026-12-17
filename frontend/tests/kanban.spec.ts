import { expect, test, type Page } from "@playwright/test";

const signIn = async (page: Page) => {
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
};

test("requires sign in and rejects invalid credentials", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByLabel("Username")).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);

  await page.getByLabel("Username").fill("wrong");
  await page.getByLabel("Password").fill("invalid");
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.locator('form [role="alert"]')).toContainText(/invalid credentials/i);
});

test("signs in, displays the kanban board, and signs out", async ({ page }) => {
  await signIn(page);
  await expect(page.getByRole("heading", { name: /Kanban Studio/i })).toBeVisible();

  await page.getByRole("button", { name: /log out/i }).click();
  await expect(page.getByLabel("Username")).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);
});

test("adds a card to a column", async ({ page }) => {
  await signIn(page);
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Playwright card");
  await firstColumn.getByPlaceholder("Details").fill("Added via e2e.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Playwright card")).toBeVisible();
});

test("edits a card inline", async ({ page }) => {
  await signIn(page);
  const card = page.getByTestId("card-card-1");
  await card.getByRole("button", { name: /edit align roadmap themes/i }).click();
  await card.getByLabel("Edit card title").fill("Refined roadmap");
  await card.getByLabel("Edit card details").fill("Updated details via e2e.");
  await card.getByRole("button", { name: /save/i }).click();
  await expect(card.getByText("Refined roadmap")).toBeVisible();
  await expect(card.getByText("Updated details via e2e.")).toBeVisible();
});

test("moves a card to the bottom of another column when dropped below existing cards", async ({
  page,
}) => {
  await signIn(page);
  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  await page.mouse.move(
    cardBox.x + cardBox.width / 2,
    cardBox.y + cardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    columnBox.x + columnBox.width / 2,
    columnBox.y + columnBox.height - 90,
    { steps: 14 }
  );
  await page.mouse.up();

  const targetCards = targetColumn.locator('[data-testid^="card-"]');
  await expect(targetCards).toHaveCount(2);
  await expect(targetCards.nth(0)).toHaveAttribute("data-testid", "card-card-6");
  await expect(targetCards.nth(1)).toHaveAttribute("data-testid", "card-card-1");
});
