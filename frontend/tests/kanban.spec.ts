import { expect, test, type Page } from "@playwright/test";
import { initialData } from "../src/lib/kanban";

const signIn = async (page: Page) => {
  await page.goto("/");
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
};

const resetBoardViaApi = async (page: Page) => {
  const status = await page.evaluate(async (seed) => {
    const resp = await fetch("/api/board", {
      method: "PUT",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(seed),
    });
    return resp.status;
  }, initialData);
  expect(status).toBe(200);
  await page.reload();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
};

test("requires sign in and rejects invalid credentials", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByLabel("Username")).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(0);

  await page.getByLabel("Username").fill("wrong");
  await page.getByLabel("Password").fill("invalid");
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.locator('form [role="alert"]')).toContainText(
    /invalid username or password/i
  );
});

test("signs in, persists edits across reload and logout/login, and restores cleanly", async ({
  page,
}) => {
  await signIn(page);
  await resetBoardViaApi(page);

  // Rename column
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  const titleInput = firstColumn.getByLabel("Column title");
  await titleInput.fill("Strategic Backlog");
  await expect(page.getByTestId("sync-status")).toHaveText("SAVED");

  // Add a card
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Persisted E2E card");
  await firstColumn.getByPlaceholder("Details").fill("Saved in SQLite.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Persisted E2E card")).toBeVisible();
  await expect(page.getByTestId("sync-status")).toHaveText("SAVED");

  // Edit an existing card inline
  const card = page.getByTestId("card-card-1");
  await card.getByRole("button", { name: /edit align roadmap themes/i }).click();
  await card.getByLabel("Edit card title").fill("Refined roadmap");
  await card.getByLabel("Edit card details").fill("Updated details via e2e.");
  await card.getByRole("button", { name: /save/i }).click();
  await expect(card.getByText("Refined roadmap")).toBeVisible();
  await expect(page.getByTestId("sync-status")).toHaveText("SAVED");

  // Drag card-1 to bottom of Review column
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
    Math.min(columnBox.y + columnBox.height - 90, 660),
    { steps: 20 }
  );
  await page.mouse.up();

  const reviewCards = targetColumn.locator('[data-testid^="card-"]');
  await expect(reviewCards).toHaveCount(2);
  await expect(reviewCards.nth(0)).toHaveAttribute("data-testid", "card-card-6");
  await expect(reviewCards.nth(1)).toHaveAttribute("data-testid", "card-card-1");
  await expect(page.getByTestId("sync-status")).toHaveText("SAVED");

  // Reload page: session cookie persists and all SQLite edits remain
  await page.reload();
  await expect(page.locator('[data-testid^="column-"]').first().getByLabel("Column title")).toHaveValue(
    "Strategic Backlog"
  );
  await expect(page.getByText("Persisted E2E card")).toBeVisible();
  const reviewCardsAfterReload = page
    .getByTestId("column-col-review")
    .locator('[data-testid^="card-"]');
  await expect(reviewCardsAfterReload).toHaveCount(2);
  await expect(reviewCardsAfterReload.nth(1)).toContainText("Refined roadmap");

  // Log out, then sign back in: all changes still persisted in SQLite
  await page.getByRole("button", { name: /log out/i }).click();
  await expect(page.getByLabel("Username")).toBeVisible();
  await signIn(page);

  await expect(page.locator('[data-testid^="column-"]').first().getByLabel("Column title")).toHaveValue(
    "Strategic Backlog"
  );
  await expect(page.getByText("Persisted E2E card")).toBeVisible();
  await expect(
    page.getByTestId("column-col-review").getByTestId("card-card-1")
  ).toContainText("Refined roadmap");

  // Restore clean initial seed board so the user sees a neat board on localhost:8000
  await resetBoardViaApi(page);
});

test("uses AI chat sidebar to update the board live and persists to SQLite", async ({
  page,
}) => {
  await signIn(page);
  await resetBoardViaApi(page);

  // Sidebar defaults to closed
  await expect(page.getByTestId("ai-chat-sidebar")).toHaveCount(0);

  // Open AI sidebar
  await page.getByTestId("toggle-ai-sidebar").click();
  const sidebar = page.getByTestId("ai-chat-sidebar");
  await expect(sidebar).toBeVisible();

  // Instruct the AI to create a card, move card-1, and delete card-2 in one step
  await sidebar
    .getByLabel("Instruction")
    .fill(
      "Create a new card titled 'AI E2E Task' with details 'Created via chat sidebar.' in the Discovery column, move 'Align roadmap themes' (card-1) to the Review column, and delete 'Gather customer signals' (card-2)."
    );
  await sidebar.getByRole("button", { name: /^send$/i }).click();

  // Wait for live AI response and Board Updated indicator
  await expect(sidebar.getByTestId("board-updated-badge")).toBeVisible({
    timeout: 45_000,
  });

  // Board updates immediately in the UI without reloading
  await expect(
    page.getByTestId("column-col-discovery").getByText("AI E2E Task")
  ).toBeVisible();
  await expect(
    page.getByTestId("column-col-review").getByTestId("card-card-1")
  ).toBeVisible();
  await expect(page.getByTestId("card-card-2")).toHaveCount(0);

  // Reload: AI edits persist from SQLite, and sidebar defaults back to closed
  await page.reload();
  await expect(page.getByTestId("ai-chat-sidebar")).toHaveCount(0);
  await expect(
    page.getByTestId("column-col-discovery").getByText("AI E2E Task")
  ).toBeVisible();
  await expect(
    page.getByTestId("column-col-review").getByTestId("card-card-1")
  ).toBeVisible();
  await expect(page.getByTestId("card-card-2")).toHaveCount(0);

  // Restore clean initial seed board
  await resetBoardViaApi(page);
});
