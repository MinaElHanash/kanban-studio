import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import Home from "@/app/page";
import { initialData } from "@/lib/kanban";
import * as api from "@/lib/api";

vi.mock("@/lib/api", () => ({
  fetchCurrentUser: vi.fn(),
  loginUser: vi.fn(),
  registerUser: vi.fn(),
  logoutUser: vi.fn(),
  fetchBoard: vi.fn(),
  saveBoard: vi.fn(),
  sendChatMessage: vi.fn(),
}));

describe("Home API-backed authentication and persistence flow", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("gates the board behind login when no active session exists", async () => {
    vi.mocked(api.fetchCurrentUser).mockResolvedValueOnce(null);

    render(<Home />);
    expect(await screen.findByLabelText("Username")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(screen.queryAllByTestId(/column-/i)).toHaveLength(0);
  });

  it("restores an active session and loads persisted board from API", async () => {
    vi.mocked(api.fetchCurrentUser).mockResolvedValueOnce({ id: 1, username: "user" });
    vi.mocked(api.fetchBoard).mockResolvedValueOnce(initialData);

    render(<Home />);
    expect(await screen.findAllByTestId(/column-/i)).toHaveLength(5);
    expect(screen.getByTestId("sync-status")).toHaveTextContent("SAVED");
  });

  it("rejects invalid credentials from backend API", async () => {
    vi.mocked(api.fetchCurrentUser).mockResolvedValueOnce(null);
    vi.mocked(api.loginUser).mockRejectedValueOnce(
      new Error("Invalid username or password.")
    );

    render(<Home />);
    await userEvent.type(await screen.findByLabelText("Username"), "wrong");
    await userEvent.type(screen.getByLabelText("Password"), "secret");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /invalid username or password/i
    );
    expect(screen.queryAllByTestId(/column-/i)).toHaveLength(0);
  });

  it("logs in via API, persists board edits, and logs out", async () => {
    vi.mocked(api.fetchCurrentUser).mockResolvedValueOnce(null);
    vi.mocked(api.loginUser).mockResolvedValueOnce({ id: 1, username: "user" });
    vi.mocked(api.fetchBoard).mockResolvedValueOnce(initialData);
    vi.mocked(api.saveBoard).mockImplementation(async (board) => board);
    vi.mocked(api.logoutUser).mockResolvedValueOnce(undefined);

    render(<Home />);
    await userEvent.type(await screen.findByLabelText("Username"), "user");
    await userEvent.type(screen.getByLabelText("Password"), "password");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findAllByTestId(/column-/i)).toHaveLength(5);

    const card = screen.getByTestId("card-card-1");
    await userEvent.click(
      card.querySelector('button[aria-label="Edit Align roadmap themes"]') as HTMLElement
    );
    const titleInput = card.querySelector('input[aria-label="Edit card title"]') as HTMLElement;
    await userEvent.clear(titleInput);
    await userEvent.type(titleInput, "Persisted title");
    await userEvent.click(
      card.querySelector('button[type="submit"]') as HTMLElement
    );

    await waitFor(() => {
      expect(api.saveBoard).toHaveBeenCalledTimes(1);
    });
    expect(vi.mocked(api.saveBoard).mock.calls[0][0].cards["card-1"].title).toBe(
      "Persisted title"
    );

    await userEvent.click(screen.getByRole("button", { name: /log out/i }));
    expect(await screen.findByLabelText("Username")).toBeInTheDocument();
    expect(api.logoutUser).toHaveBeenCalledTimes(1);
  });

  it("supports creating a new account with password confirmation validation", async () => {
    vi.mocked(api.fetchCurrentUser).mockResolvedValueOnce(null);
    vi.mocked(api.registerUser).mockResolvedValueOnce({ id: 2, username: "alice" });
    vi.mocked(api.fetchBoard).mockResolvedValueOnce(initialData);

    render(<Home />);
    await userEvent.click(await screen.findByRole("tab", { name: /create account/i }));

    await userEvent.type(screen.getByLabelText("Username"), "alice");
    await userEvent.type(screen.getByLabelText("Password"), "secret123");
    await userEvent.type(screen.getByLabelText("Confirm Password"), "mismatch");
    await userEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /passwords do not match/i
    );
    expect(api.registerUser).not.toHaveBeenCalled();

    const confirmInput = screen.getByLabelText("Confirm Password");
    await userEvent.clear(confirmInput);
    await userEvent.type(confirmInput, "secret123");
    await userEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findAllByTestId(/column-/i)).toHaveLength(5);
    expect(api.registerUser).toHaveBeenCalledWith("alice", "secret123");
  });
});
