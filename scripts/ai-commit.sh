#!/usr/bin/env bash
# Run the test suite and create an AI-co-authored commit.
#
# Usage:
#   scripts/ai-commit.sh "<type>: <subject>" ["<body>"] [--red]
#
# --red skips the test run for an intentional TDD RED test commit.

set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

usage() {
    cat <<'EOF'
Usage: scripts/ai-commit.sh "<type>: <subject>" ["<body>"] [--red]

Examples:
  scripts/ai-commit.sh "test: add failing auth tests" --red
  scripts/ai-commit.sh "feat: implement auth endpoints" "Add JWT login and registration."

Runs ./run.sh --test before committing unless --red is supplied.
The commit is staged with `git add -A` and always includes the AI co-author trailer.
EOF
}

red=0
positional=()
for arg in "$@"; do
    case "$arg" in
        --red) red=1 ;;
        --help | -h) usage; exit 0 ;;
        -*) echo "Unknown flag: $arg" >&2; usage >&2; exit 1 ;;
        *) positional+=("$arg") ;;
    esac
done

subject="${positional[0]:-}"
body="${positional[1]:-}"

if [[ -z "$subject" ]]; then
    usage >&2
    exit 1
fi
if ((${#positional[@]} > 2)); then
    echo "Too many arguments. Quote the body as a single argument." >&2
    exit 1
fi
if [[ ! "$subject" =~ ^[a-z]+(\([^\)]+\))?:\ .+ ]]; then
    echo "Subject must look like \"type: short description\" (e.g. \"feat: add auth\")." >&2
    exit 1
fi
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "Not inside a git repository." >&2
    exit 1
fi

if ((red)); then
    echo "==> RED commit: skipping the test suite (--red)"
else
    echo "==> Running tests before commit"
    if ! "$ROOT/run.sh" --test; then
        echo "Tests failed; commit aborted. Use --red only for an intentional TDD RED commit." >&2
        exit 1
    fi
fi

git add -A
if git diff --cached --quiet; then
    echo "Nothing staged to commit." >&2
    exit 1
fi

message_file="$(mktemp "${TMPDIR:-/tmp}/eventide-commit-XXXXXX")"
trap 'rm -f "$message_file"' EXIT

{
    printf '%s\n' "$subject"
    if [[ -n "$body" ]]; then
        printf '\n%s\n' "$body"
    fi
    # Never use a users.noreply.github.com address here: GitHub resolves those
    # to real accounts and can falsely credit an unrelated person. A non-GitHub
    # address keeps the disclosure as plain text without linking a real person.
    printf '\n\nCo-authored-by: OpenCode <noreply@opencode.ai>\n'
} >"$message_file"

git commit --cleanup=verbatim -F "$message_file"
