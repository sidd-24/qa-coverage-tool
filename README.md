# 🧪 AI-Assisted QA Coverage Analysis & Regression Testing Tool

![Regression Test Suite](https://github.com/sidd-24/qa-coverage-tool/actions/workflows/regression.yml/badge.svg)

> A small QA project: a feature spec, the code that implements it, hand-written regression suites in Python and TypeScript, an LLM script (Groq) that drafts extra tests for review, and a hand-maintained coverage gap list, all run in GitHub Actions.

---

![Terminal output of the coverage report: 33 tests passed, 100 % line coverage, two open coverage gaps](docs/coverage-report.png)

## 📌 Project Overview

Manual test writing is slow and rarely keeps pace with feature development. This project takes one feature, user authentication, through a full QA loop:

1. The feature is written down as plain acceptance criteria (`features/sample_feature.md`).
2. It is implemented as a small in-memory service, once in Python (`app/auth.py`) and once in TypeScript (`src/auth.ts`).
3. Hand-written regression tests check every acceptance criterion against that code, with coverage measured on the code under test.
4. An LLM script drafts additional tests from the feature text. The drafts land in a separate folder and stay out of the regression run until a human has reviewed them.
5. Known gaps in test coverage are tracked by hand in `coverage_gaps.json`.

The goal was not to replace human judgment in testing, but to cut the repetitive scaffolding work so engineers can focus on what actually needs thinking.

---

## 🎯 Objectives

- Use an LLM to speed up the first draft of tests from a feature description
- Build a reusable regression testing layer in both Python and TypeScript
- Track known coverage gaps across features in one place
- Run every suite in CI on each push and pull request

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Code under test | Python 3.11 (`app/auth.py`), TypeScript (`src/auth.ts`) |
| AI test drafts | Groq API (`openai/gpt-oss-120b`, configurable with `GROQ_MODEL`) |
| Python testing | `pytest`, `pytest-cov` |
| TypeScript testing | `Jest`, `ts-jest` |
| Coverage | `pytest --cov=app`, Jest `--coverage` on `src/` |
| Gap tracking | Small Python CLI over a hand-maintained JSON file |
| CI/CD | GitHub Actions |
| Environment | Python 3.11, Node 20, Linux (Ubuntu in CI) |

---

## 📁 Project Structure

```
qa-coverage-tool/
├── .github/
│   └── workflows/
│       └── regression.yml          # CI: both suites + open gaps on every push/PR
├── app/
│   └── auth.py                     # Python implementation of the feature (code under test)
├── src/
│   └── auth.ts                     # TypeScript implementation of the same feature
├── features/
│   └── sample_feature.md           # Feature description and acceptance criteria
├── scripts/
│   ├── generate_tests.py           # CLI: drafts tests from a feature file via Groq
│   └── coverage_gap_tracker.py     # CLI: list / add / close gaps in coverage_gaps.json
├── tests/
│   ├── python/
│   │   ├── conftest.py             # Shared fixtures (auth service, fake clock, logged-in user)
│   │   ├── test_patterns.py        # Reusable assertion patterns
│   │   ├── test_regression.py      # Hand-written regression tests for app/auth.py
│   │   ├── test_generate_tests.py  # Tests for the generator CLI (fake LLM client)
│   │   └── test_gap_tracker.py     # Tests for the gap tracker CLI
│   └── typescript/
│       ├── patterns.ts             # Reusable TS assertion patterns
│       └── regression.test.ts      # Hand-written regression tests for src/auth.ts
├── coverage_gaps.json              # Hand-maintained list of known gaps
├── pytest.ini                      # Test paths; skips tests/python/generated
├── requirements.txt
├── package.json                    # Jest config (coverage from src/, skips generated/)
└── tsconfig.json
```

---

## 🚀 How It Works

### 1. Write a Feature Description

Drop a plain markdown file into `features/` describing what the feature does and its acceptance criteria. No special format required — just write it like you would for a ticket.

```markdown
# Feature: User Authentication
## Acceptance Criteria
- User can register with email and password
- Password must be at least 8 characters
- User receives error on duplicate email
- User can log in with valid credentials
- User gets 401 on invalid credentials
- Session token expires after 24 hours
- User can log out and token is invalidated
```

### 2. The Code Under Test

`app/auth.py` and `src/auth.ts` implement that feature as an in-memory service (no database, no HTTP server). Each method returns a response shaped like an API reply, `{status, data, error}`, using HTTP status codes: `201` on registration, `400` for a bad email or short password, `409` for a duplicate email, `401` for bad credentials or an invalid/expired token. Passwords are stored as salted PBKDF2 hashes. The clock is injectable, so the 24-hour session expiry can be tested without waiting.

### 3. Regression Layer Runs

The hand-written `test_regression.py` and `regression.test.ts` form the permanent baseline: at least one test per acceptance criterion, including the edges (a password of exactly 8 characters, a token one second before and exactly at 24 hours, logging out with an expired token). They are never auto-generated.

```bash
# Python
pytest --cov=app --cov-report=term-missing

# TypeScript
npm run test:coverage
```

Coverage is measured on the application code only (`app/` for Python, `src/` for TypeScript), not on the test files.

### 4. Draft More Tests with AI

```bash
python scripts/generate_tests.py features/sample_feature.md --framework pytest \
    --out tests/python/generated/test_sample_feature.py

python scripts/generate_tests.py features/sample_feature.md --framework jest \
    --out tests/typescript/generated/sample_feature.test.ts
```

The script sends the feature description to Groq, strips any markdown code fences from the reply and writes the code to `--out`. It refuses to overwrite an existing file, so a reviewed draft is never replaced by accident, and it doesn't save a reply that was cut off at the token limit.

The model only sees the feature text, not the code, so a draft is a starting point: review it, point it at `app/auth.py` or `src/auth.ts`, then move it into `tests/python/` or `tests/typescript/` to make it part of the regression run. Until then, anything under a `generated/` folder is skipped by both `pytest` and Jest. No AI-generated tests are committed in this repo yet.

`tests/python/test_generate_tests.py` tests the script itself with a fake Groq client, so it needs no network and no API key.

### 5. Track Coverage Gaps

`coverage_gaps.json` is maintained by hand: you add a gap when you notice something that is not tested yet, and close it once it is. The CLI only reads and edits that file; it does not detect gaps on its own.

```bash
# See all open gaps
python scripts/coverage_gap_tracker.py open

# Close a gap once covered
python scripts/coverage_gap_tracker.py close GAP-002

# Add a newly discovered gap
python scripts/coverage_gap_tracker.py add "Payments" "Refund flow" "high" "Not yet automated"

# Run the Python tests with coverage, then list open gaps
python scripts/coverage_gap_tracker.py report
```

### 6. CI/CD Runs Automatically

Every push to `master` (and every pull request to it) triggers GitHub Actions, which:
- Runs the Python tests with coverage of `app/` (XML report uploaded as an artifact)
- Runs the TypeScript tests with coverage of `src/`
- Prints all open coverage gaps

CI does not call the LLM and needs no API key.

---

## ⚙️ Setup & Installation

### Prerequisites

- Python 3.11+
- Node.js 20+
- A free [Groq API key](https://console.groq.com), only needed for `generate_tests.py`

### 1. Clone the repo

```bash
git clone https://github.com/sidd-24/qa-coverage-tool.git
cd qa-coverage-tool
```

### 2. Set up Python environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
```

### 3. Set up Node

```bash
npm ci
```

### 4. Configure environment (only for test generation)

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
```

> ⚠️ Never commit `.env` — it's in `.gitignore`.

---

## 📊 Sample Output

Python (`pytest --cov=app --cov-report=term-missing`), 17 regression tests, 9 tests for the generator CLI and 7 for the gap tracker CLI:

```
tests/python/test_regression.py::TestAuthRegistration::test_register_with_email_and_password PASSED
tests/python/test_regression.py::TestAuthRegistration::test_password_under_8_chars_rejected PASSED
tests/python/test_regression.py::TestAuthRegistration::test_password_of_exactly_8_chars_accepted PASSED
tests/python/test_regression.py::TestAuthRegistration::test_password_length_counts_an_emoji_as_one_character PASSED
tests/python/test_regression.py::TestAuthRegistration::test_duplicate_email_rejected PASSED
tests/python/test_regression.py::TestAuthRegistration::test_invalid_email_rejected PASSED
tests/python/test_regression.py::TestAuthLogin::test_login_with_valid_credentials PASSED
tests/python/test_regression.py::TestAuthLogin::test_wrong_password_returns_401 PASSED
tests/python/test_regression.py::TestAuthLogin::test_unknown_email_returns_401 PASSED
tests/python/test_regression.py::TestAuthLogin::test_unknown_email_costs_the_same_hashing_work PASSED
tests/python/test_regression.py::TestAuthSessions::test_token_identifies_user PASSED
tests/python/test_regression.py::TestAuthSessions::test_token_still_valid_just_before_24_hours PASSED
tests/python/test_regression.py::TestAuthSessions::test_token_expires_after_24_hours PASSED
tests/python/test_regression.py::TestAuthSessions::test_unknown_token_rejected PASSED
tests/python/test_regression.py::TestAuthSessions::test_logout_invalidates_token PASSED
tests/python/test_regression.py::TestAuthSessions::test_logout_with_unknown_token_returns_401 PASSED
tests/python/test_regression.py::TestAuthSessions::test_logout_with_expired_token_returns_401 PASSED

Name              Stmts   Miss  Cover   Missing
-----------------------------------------------
app/__init__.py       0      0   100%
app/auth.py          47      0   100%
-----------------------------------------------
TOTAL                47      0   100%
33 passed
```

TypeScript (`npm run test:coverage`):

```
----------|---------|----------|---------|---------|-------------------
File      | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s
----------|---------|----------|---------|---------|-------------------
All files |     100 |     92.3 |     100 |     100 |
 auth.ts  |     100 |     92.3 |     100 |     100 | 37
----------|---------|----------|---------|---------|-------------------
Tests:       16 passed, 16 total
```

The one uncovered branch is the default real clock (`Date.now`); the tests always inject a fake clock.

Open gaps (`python scripts/coverage_gap_tracker.py open`):

```
==================================================
COVERAGE GAPS (2 found)
==================================================

[GAP-002] User Authentication — Token invalidation on logout
  Status  : open
  Priority: medium
  Notes   : Requires integration test with real token store

[GAP-003] Payments — Refund flow
  Status  : open
  Priority: high
  Notes   : Not yet automated
```

---

## 🔄 Day-to-Day Workflow

```
New feature arrives
       ↓
Write features/my_feature.md and implement it
       ↓
Write regression tests for each acceptance criterion
       ↓
python scripts/generate_tests.py features/my_feature.md --out tests/python/generated/test_my_feature.py
       ↓
Review the draft, adapt it to the real code, move what is useful into tests/python/
       ↓
pytest --cov=app
       ↓
Log anything still untested: python scripts/coverage_gap_tracker.py add ...
       ↓
git push  →  GitHub Actions runs everything automatically
```

---

## 💡 Key Design Decisions

**Why Groq?** Free tier with no credit card and fast inference, which suits a dev tool you run often.

**Why separate generated vs hand-written tests?** AI-generated tests are a starting point — they get reviewed and adjusted. The regression baseline (`test_regression.py`, `regression.test.ts`) is always hand-authored and represents ground truth that must never break, so drafts are kept out of it until a human has signed off.

**Why measure coverage on `app/` and `src/` only?** Coverage of the test files themselves says nothing about the product. Measuring the code under test shows which behaviour the suite actually exercises.

**Why a JSON gap tracker instead of a proper database?** Simplicity. The gaps file lives in the repo, gets committed alongside code, and is visible in PRs. No external tooling needed.

**Why both Python and TypeScript?** Real projects have mixed stacks. The same feature is implemented and tested in both languages, so the test patterns can be compared side by side.

---

## 🔐 Security Notes

- The Groq API key is only needed locally for `generate_tests.py`; tests and CI do not use it
- `.env` is in `.gitignore` and must never be committed
- Rotate keys immediately if accidentally exposed in git history

---

## 📄 License

MIT, see [LICENSE](LICENSE).
