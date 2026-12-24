import crypto from "crypto";
import { AuthService, SESSION_TTL_MS } from "../../src/auth";
import {
  assertValidToken,
  assertSuccessResponse,
  assertErrorResponse,
} from "./patterns";

const EMAIL = "user@example.com";
const PASSWORD = "password123";

let now: number;
let auth: AuthService;

beforeEach(() => {
  now = 1_700_000_000_000;
  auth = new AuthService(() => now);
});

const loginToken = (): string => {
  auth.register(EMAIL, PASSWORD);
  return auth.login(EMAIL, PASSWORD).data!.token as string;
};

describe("Auth Registration — Regression", () => {
  test("registers a user with email and password", () => {
    const res = auth.register(EMAIL, PASSWORD);
    assertSuccessResponse(res, 201);
    expect(res.data!.email).toBe(EMAIL);
  });

  test("rejects password shorter than 8 characters", () => {
    assertErrorResponse(auth.register(EMAIL, "abc1234"), 400);
  });

  test("accepts a password of exactly 8 characters", () => {
    assertSuccessResponse(auth.register(EMAIL, "abcd1234"), 201);
  });

  test("counts an emoji as one password character", () => {
    assertErrorResponse(auth.register(EMAIL, "\u{1F600}".repeat(7)), 400);
  });

  test("rejects duplicate email, ignoring case", () => {
    auth.register(EMAIL, PASSWORD);
    assertErrorResponse(auth.register(EMAIL.toUpperCase(), "anotherpass1"), 409);
  });

  test("rejects an invalid email", () => {
    assertErrorResponse(auth.register("not-an-email", PASSWORD), 400);
  });
});

describe("Auth Login — Regression", () => {
  test("valid credentials return a token", () => {
    assertValidToken(loginToken());
  });

  test("wrong password returns 401", () => {
    auth.register(EMAIL, PASSWORD);
    assertErrorResponse(auth.login(EMAIL, "wrongpass123"), 401);
  });

  test("unknown email returns 401", () => {
    assertErrorResponse(auth.login("nobody@example.com", PASSWORD), 401);
  });

  test("unknown email costs the same hashing work", () => {
    // without it, a fast reply would reveal that the email is not registered
    const hashing = jest.spyOn(crypto, "pbkdf2Sync");
    auth.login("nobody@example.com", PASSWORD);
    expect(hashing).toHaveBeenCalledTimes(1);
    hashing.mockRestore();
  });
});

describe("Sessions — Regression", () => {
  test("token identifies the logged-in user", () => {
    const res = auth.currentUser(loginToken());
    assertSuccessResponse(res);
    expect(res.data!.email).toBe(EMAIL);
  });

  test("token is still valid just before 24 hours", () => {
    const token = loginToken();
    now += SESSION_TTL_MS - 1;
    assertSuccessResponse(auth.currentUser(token));
  });

  test("token expires after 24 hours", () => {
    const token = loginToken();
    now += SESSION_TTL_MS;
    assertErrorResponse(auth.currentUser(token), 401);
  });

  test("logout invalidates the token", () => {
    const token = loginToken();
    assertSuccessResponse(auth.logout(token));
    assertErrorResponse(auth.currentUser(token), 401);
  });

  test("logout with an unknown token returns 401", () => {
    assertErrorResponse(auth.logout("not-a-real-token"), 401);
  });

  test("logout with an expired token returns 401", () => {
    const token = loginToken();
    now += SESSION_TTL_MS;
    assertErrorResponse(auth.logout(token), 401);
  });
});
