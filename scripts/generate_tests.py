"""
Drafts tests for a feature description with an LLM (Groq) and writes them to a file.
The output is a draft for human review, not part of the regression suite.

Usage:
    python scripts/generate_tests.py features/sample_feature.md --framework pytest \
        --out tests/python/generated/test_sample_feature.py
"""
import argparse
import os
import re
import sys
from groq import Groq
from dotenv import load_dotenv

# language named in the prompt for each supported test framework
FRAMEWORKS = {"pytest": "python", "jest": "typescript"}
CODE_FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)

def generate_tests_from_feature(feature_path: str, language: str = "python"):
    """Use Groq to generate test scenarios - free tier available."""

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    with open(feature_path, "r", encoding="utf-8") as f:
        feature_content = f.read()

    prompt = f"""
You are a QA engineer. Given this feature description, generate comprehensive test cases.

Feature:
{feature_content}

Generate test cases in {language}. Requirements:
- Cover happy path, edge cases, and error cases
- Use pytest (Python) or Jest (TypeScript)
- Include clear test names describing what is being tested
- Add comments explaining the intent of each test group
- Return ONLY the code, no explanation

For Python, use pytest with a mock/stub pattern (no real HTTP calls).
For TypeScript, use Jest with mock functions.
"""

    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        messages=[{"role": "user", "content": prompt}],
        # gpt-oss reasons before answering and those tokens count towards the limit
        max_tokens=8000
    )

    choice = response.choices[0]
    if choice.finish_reason == "length":
        sys.exit("The reply was cut off at the token limit - split the feature into smaller files")
    return choice.message.content

def strip_code_fences(text: str) -> str:
    """Keep only the code when the model wraps it in ``` fences despite the prompt."""
    blocks = CODE_FENCE.findall(text)
    return ("\n\n".join(blocks) if blocks else text).strip() + "\n"

def main(argv=None):
    parser = argparse.ArgumentParser(description="Draft tests for a feature description with Groq.")
    parser.add_argument("feature", help="feature description, e.g. features/sample_feature.md")
    parser.add_argument("--framework", choices=FRAMEWORKS, default="pytest")
    parser.add_argument("--out", required=True, help="file to write the draft tests to")
    args = parser.parse_args(argv)

    if os.path.exists(args.out):
        # never overwrite a draft someone may already have reviewed and edited
        sys.exit(f"{args.out} already exists - delete it or choose another --out")

    load_dotenv()
    text = generate_tests_from_feature(args.feature, FRAMEWORKS[args.framework])
    if not text:
        sys.exit("The model returned no text - try again")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(strip_code_fences(text))
    print(f"Wrote draft tests to {args.out} - review them before adding them to the regression suite")

if __name__ == "__main__":
    main()
