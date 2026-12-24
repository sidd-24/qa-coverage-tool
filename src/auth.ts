// User authentication as described in features/sample_feature.md.
// TypeScript twin of app/auth.py: a small in-memory service the Jest suite tests.
import { pbkdf2Sync, randomBytes, timingSafeEqual } from "crypto";

export const MIN_PASSWORD_LENGTH = 8;
export const SESSION_TTL_MS = 24 * 60 * 60 * 1000;

export interface AuthResponse {
  status: number;
  data: Record<string, unknown> | null;
  error: string | null;
}

const success = (status: number, data: Record<string, unknown>): AuthResponse => ({
  status,
  data,
  error: null,
});

const failure = (status: number, error: string): AuthResponse => ({
  status,
  data: null,
  error,
});

const hashPassword = (password: string, salt: Buffer): Buffer =>
  pbkdf2Sync(password, salt, 100_000, 64, "sha512");

// stands in for an unknown email, so that login takes as long as with a wrong password
const UNKNOWN_USER = { salt: randomBytes(16), hash: randomBytes(64) };

export class AuthService {
  private users = new Map<string, { salt: Buffer; hash: Buffer }>();
  private sessions = new Map<string, { email: string; expiresAt: number }>();

  // clock is injectable so tests can jump 24 hours ahead without waiting
  constructor(private clock: () => number = Date.now) {}

  register(email: string, password: string): AuthResponse {
    email = email.trim().toLowerCase();
    if (!email.includes("@")) return failure(400, "Invalid email");
    // count characters as Python does: .length would count an emoji as two
    if ([...password].length < MIN_PASSWORD_LENGTH) {
      return failure(400, `Password must be at least ${MIN_PASSWORD_LENGTH} characters`);
    }
    if (this.users.has(email)) return failure(409, "Email already exists");

    const salt = randomBytes(16);
    this.users.set(email, { salt, hash: hashPassword(password, salt) });
    return success(201, { email });
  }

  login(email: string, password: string): AuthResponse {
    email = email.trim().toLowerCase();
    // same answer and same hashing work for an unknown email and a wrong password,
    // so neither the reply nor its timing shows which emails exist
    const user = this.users.get(email) ?? UNKNOWN_USER;
    if (!timingSafeEqual(user.hash, hashPassword(password, user.salt))) {
      return failure(401, "Invalid credentials");
    }

    const token = randomBytes(32).toString("base64url");
    const expiresAt = this.clock() + SESSION_TTL_MS;
    this.sessions.set(token, { email, expiresAt });
    return success(200, { token, expiresAt });
  }

  currentUser(token: string): AuthResponse {
    const session = this.sessions.get(token);
    if (!session || this.clock() >= session.expiresAt) {
      this.sessions.delete(token);
      return failure(401, "Invalid or expired token");
    }
    return success(200, { email: session.email });
  }

  logout(token: string): AuthResponse {
    const session = this.currentUser(token);
    if (session.error) return session;
    this.sessions.delete(token);
    return success(200, {});
  }
}
