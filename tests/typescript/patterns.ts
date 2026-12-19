// Reusable TypeScript test patterns
import { expect } from "@jest/globals";
import { AuthResponse } from "../../src/auth";

export const assertValidToken = (token: string): void => {
  expect(token).toBeDefined();
  expect(token.length).toBeGreaterThan(10);
  expect(typeof token).toBe("string");
};

export const assertSuccessResponse = (res: AuthResponse, status = 200): void => {
  expect(res.status).toBe(status);
  expect(res.data).not.toBeNull();
  expect(res.error).toBeNull();
};

export const assertErrorResponse = (res: AuthResponse, status: number): void => {
  expect(res.status).toBe(status);
  expect(res.error).toBeTruthy();
  expect(res.data).toBeNull();
};
