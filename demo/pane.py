#!/usr/bin/env python3
import base64
import shutil
import signal
import sys
import textwrap
import time

DIM, BOLD, RESET = "\033[2m", "\033[1m", "\033[0m"
GREEN, ORANGE, BLUE, RED, YELLOW = "\033[32m", "\033[38;5;209m", "\033[38;5;111m", "\033[31m", "\033[33m"

SCENES = {
    "flaky": {
        "title": "Fix flaky checkout test",
        "state": "done",
        "body": [
            ("user", "run the checkout test suite and tell me what is slow"),
            ("tool", "Bash(pytest tests/checkout --durations 3 -q)", ["2.41s call  test_totals.py::test_totals_with_discount", "1.98s call  test_shipping.py::test_free_shipping_limit", "42 passed in 9.3s"]),
            ("say", "Two tests take most of the time. Both create 200 products through the API. A factory that writes to the database directly would cut the suite to about 3 seconds."),
            ("user", "ok do that"),
            ("tool", "Update(tests/factories.py)", ["31 + def make_products(n, **fields):", "32 +     rows = [Product(**fields) for _ in range(n)]", "33 +     return Product.objects.bulk_create(rows)"]),
            ("tool", "Bash(pytest tests/checkout -q)", ["42 passed in 2.9s"]),
            ("say", "The suite now runs in 2.9 seconds."),
            ("done", "Worked for 1m 05s"),
            ("user", "the checkout totals test fails about one run in ten. find out why"),
            ("say", "I ran the test 50 times and it failed 6 times. Each failure had a cart with two extra items."),
            ("tool", "Bash(pytest tests/checkout/test_totals.py --count 50 -q)", ["44 passed, 6 failed in 41.2s"]),
            ("say", "The cause is a shared fixture. `cart` in conftest.py has session scope, so two tests write to the same cart when they run in parallel."),
            ("tool", "Update(tests/conftest.py)", ["12 - @pytest.fixture(scope=\"session\")", "12 + @pytest.fixture"]),
            ("tool", "Bash(pytest tests/checkout --count 50 -q -n 4)", ["600 passed in 58.7s"]),
            ("tool", "Bash(git commit -am \"Give each test its own cart\")", ["[fix/cart-fixture 8d2e41c] Give each test its own cart", "1 file changed, 1 insertion(+), 1 deletion(-)"]),
            ("say", "The test passed 50 runs in a row with 4 workers. The commit is on the branch fix/cart-fixture and is not pushed. Tell me if you want a pull request."),
            ("done", "Worked for 3m 12s"),
        ],
    },
    "react": {
        "title": "Upgrade to React 19",
        "state": "working",
        "body": [
            ("user", "what version of react are we on and what blocks an upgrade"),
            ("tool", "Bash(pnpm why react)", ["react 18.2.0", "react-dom 18.2.0", "3 dependents pin react 18"]),
            ("say", "The app is on 18.2. Three packages pin React 18: react-select 5.7, our fork of react-table and storybook 7. New versions of all three support 19."),
            ("tool", "Bash(pnpm up react-select@latest storybook@latest)", ["Packages: +41 -37", "Done in 18.4s"]),
            ("done", "Worked for 48s"),
            ("user", "upgrade the web app to react 19 and fix what breaks"),
            ("say", "I upgraded react and react-dom to 19.0 and ran the type check. 14 files fail."),
            ("tool", "Bash(pnpm tsc --noEmit)", ["Found 31 errors in 14 files."]),
            ("say", "Most errors are the removed `defaultProps` on function components and the new ref type. I am fixing them file by file."),
            ("tool", "Update(src/components/PriceTag.tsx)", ["8 - PriceTag.defaultProps = { currency: \"EUR\" }", "3 + export function PriceTag({ amount, currency = \"EUR\" }: Props) {"]),
            ("tool", "Update(src/components/Modal.tsx)", ["21 - const Modal = forwardRef<HTMLDivElement, Props>((props, ref) => {", "21 + function Modal({ ref, ...props }: Props & { ref?: Ref<HTMLDivElement> }) {"]),
            ("tool", "Bash(pnpm tsc --noEmit)", ["Found 9 errors in 4 files."]),
            ("say", "22 errors are gone. The last 9 are in the table code, where our fork still uses the old ref type."),
            ("work", "Fixing type errors… (6m 40s · ↓ 22.4k tokens)"),
        ],
    },
    "review": {
        "title": "Review PR #482",
        "state": "done",
        "body": [
            ("user", "review PR 482 before I merge it"),
            ("tool", "Bash(gh pr diff 482 --stat)", ["9 files changed, 214 insertions(+), 61 deletions(-)"]),
            ("say", "I found two problems and one small point."),
            ("say", "1. orders/export.py line 88 builds the SQL with an f-string from `sort_by`. A caller can pass any text. Use a fixed list of column names."),
            ("say", "2. The new index on orders(created_at) is created without CONCURRENTLY. It will lock the table during the deploy."),
            ("say", "3. Small: the test name test_export_2 does not say what it checks."),
            ("say", "The rest is fine. I did not find a problem in the CSV writer or in the pagination."),
            ("done", "Worked for 1m 48s"),
        ],
    },
    "limits": {
        "title": "Add rate limits to search API",
        "state": "blocked",
        "body": [
            ("user", "add a rate limit of 60 requests per minute to /v1/search and roll it out to staging"),
            ("say", "The limit is in place as a middleware with a Redis counter per API key. Unit tests pass."),
            ("tool", "Bash(go test ./internal/ratelimit/...)", ["ok   api/internal/ratelimit   0.412s"]),
            ("say", "Next I apply the config to staging."),
        ],
        "ask": {
            "kind": "Bash command",
            "command": "kubectl apply -f deploy/staging/rate-limit.yaml",
            "why": "Apply the rate limit config to the staging cluster",
            "options": ["Yes", "Yes, and don't ask again for kubectl apply commands", "No, and tell Claude what to do differently (esc)"],
        },
    },
    "uuid": {
        "title": "Migrate users table to UUIDs",
        "state": "working",
        "body": [
            ("user", "which tables have a foreign key to users.id"),
            ("tool", "Bash(psql $DEV_DB -c '\\d+ users' | grep -c REFERENCES)", ["7"]),
            ("say", "7 tables: orders, sessions, api_keys, invoices, audit_log, team_members and notifications. audit_log is the largest with 2.1M rows."),
            ("done", "Worked for 22s"),
            ("user", "plan and run the migration of users.id from serial to uuid on the dev database"),
            ("say", "The plan has four steps: add the uuid column, backfill it, switch the foreign keys, then drop the old column. 7 tables point to users.id."),
            ("tool", "Bash(psql $DEV_DB -f migrations/0041_users_uuid_add.sql)", ["ALTER TABLE", "CREATE INDEX"]),
            ("tool", "Bash(psql $DEV_DB -f migrations/0042_users_uuid_backfill.sql)", ["UPDATE 184392"]),
            ("say", "The backfill is done. I am switching the foreign keys now, one table at a time."),
            ("tool", "Bash(psql $DEV_DB -f migrations/0043_fk_orders.sql)", ["ALTER TABLE", "UPDATE 412877"]),
            ("tool", "Bash(psql $DEV_DB -f migrations/0043_fk_sessions.sql)", ["ALTER TABLE", "UPDATE 96120"]),
            ("say", "orders and sessions are switched. 5 tables are left. audit_log comes last because it is the largest."),
            ("work", "Running migration 0043… (4m 05s · ↓ 9.1k tokens)"),
        ],
    },
    "changelog": {
        "title": "Write changelog for 2.4",
        "state": "idle",
        "body": [
            ("user", "when was the last release and how many PRs were merged since"),
            ("tool", "Bash(git describe --tags --abbrev=0)", ["v2.3.0"]),
            ("tool", "Bash(git log -1 --format=%ad --date=short v2.3.0)", ["2026-10-14"]),
            ("say", "The last release is v2.3.0 from 14 October. 37 pull requests were merged since then."),
            ("done", "Worked for 12s"),
            ("user", "write the changelog for 2.4 from the merged PRs since the last tag"),
            ("tool", "Bash(git log v2.3.0..HEAD --merges --oneline | wc -l)", ["37"]),
            ("say", "CHANGELOG.md has a new 2.4.0 section with 37 merged pull requests in three groups: 9 features, 21 fixes, 7 internal changes."),
            ("say", "Two entries need your eyes. #455 changes the default page size from 50 to 25, so I marked it as a breaking change. #461 has no description, and I wrote its line from the diff."),
            ("done", "Worked for 2m 03s"),
            ("user", "add a short upgrade note for the page size change"),
            ("tool", "Update(CHANGELOG.md)", ["14 + ### Upgrade notes", "15 + The default page size is now 25. Pass `limit=50` to keep the old value."]),
            ("say", "The upgrade note is in. It sits under the 2.4.0 heading, above the list of features."),
            ("done", "Worked for 31s"),
        ],
    },
    "quickstart": {
        "title": "Rewrite the quickstart",
        "state": "working",
        "body": [
            ("user", "how long does a new user need to get to the first API call today"),
            ("say", "I followed the quickstart as written on a clean machine. It took 23 minutes. 11 of them went on the webhook setup, which the first call does not need."),
            ("done", "Worked for 4m 10s"),
            ("user", "the quickstart is too long. rewrite it so a new user makes the first API call in 5 minutes"),
            ("say", "The current page has 2,100 words and the first API call comes after the section on webhooks. I am moving it to the top."),
            ("tool", "Read(docs/quickstart.md)", ["Read 312 lines"]),
            ("say", "New order: install, get a key, first call, read the response. Auth details and webhooks move to their own pages."),
            ("tool", "Write(docs/quickstart.md)", ["Wrote 96 lines"]),
            ("work", "Testing every code sample… (2m 31s · ↓ 6.8k tokens)"),
        ],
    },
    "german": {
        "title": "Translate docs to German",
        "state": "idle",
        "body": [
            ("user", "translate the getting started section to German. keep code and product names in English"),
            ("say", "All 6 pages of Getting Started are translated in docs/de/. Code blocks, product names and API field names stay in English."),
            ("tool", "Bash(pnpm docs:build --locale de)", ["Build finished. 6 pages, 0 broken links."]),
            ("say", "I used \"Sie\" for the reader. Tell me if the docs should use \"du\"."),
            ("done", "Worked for 5m 27s"),
        ],
    },
}


def osc(text):
    sys.stdout.write("\033]%s\033\\" % text)


def report(scene):
    state = scene["state"]
    msg = base64.b64encode(scene["title"].encode()).decode()
    pairs = "state=%s:app=claude-code:msg=%s" % (state, msg)
    if state == "blocked":
        pairs = "state=blocked:kind=permission:app=claude-code:msg=%s" % msg
    osc("7501;" + pairs)


def wrap(text, width, first, rest):
    lines = textwrap.wrap(text, max(20, width - len(first))) or [""]
    return [first + lines[0]] + [rest + l for l in lines[1:]]


def body_lines(scene, cols):
    out = []
    width = cols - 2
    for item in scene["body"]:
        kind = item[0]
        if kind == "user":
            for n, l in enumerate(wrap(item[1], width, "  ", "  ")):
                out.append(DIM + ("❯ " if n == 0 else "  ") + l.strip() + RESET)
        elif kind == "say":
            lines = wrap(item[1], width, "  ", "  ")
            out.append("● " + lines[0].strip())
            out.extend(lines[1:])
        elif kind == "tool":
            out.append(GREEN + "●" + RESET + " " + BOLD + item[1][:width - 2] + RESET)
            for n, l in enumerate(item[2]):
                mark = "  ⎿ " if n == 0 else "    "
                color = RED if l.lstrip()[:5].find(" - ") > 0 else GREEN if l.lstrip()[:5].find(" + ") > 0 else DIM
                out.append(DIM + mark + RESET + color + l[:width - 5] + RESET)
        elif kind == "done":
            out.append(DIM + "✻ " + item[1] + RESET)
        elif kind == "work":
            out.append(ORANGE + "✻ " + item[1] + RESET)
        out.append("")
    return out


def foot_lines(scene, cols):
    rule = DIM + "─" * (cols - 2) + RESET
    ask = scene.get("ask")
    if ask:
        out = [BLUE + "─" * (cols - 2) + RESET, " " + BOLD + ask["kind"] + RESET, "", "   " + ask["command"], DIM + "   " + ask["why"] + RESET, "",
               " Do you want to proceed?"]
        for n, option in enumerate(ask["options"], 1):
            out.append((BLUE + " ❯ %d. %s" + RESET) % (n, option) if n == 1 else "   %d. %s" % (n, option))
        return out
    hint = "esc to interrupt" if scene["state"] == "working" else "shift+tab to cycle"
    return [rule, "❯ ", rule, YELLOW + "  ⏵⏵ auto mode on" + RESET + DIM + " (%s)" % hint + RESET]


def draw(scene):
    cols, rows = shutil.get_terminal_size((80, 24))
    body, foot = body_lines(scene, cols), foot_lines(scene, cols)
    room = max(1, rows - len(foot))
    body = body[-room:]
    sys.stdout.write("\033[H\033[2J" + "\r\n".join(" " + l for l in body + foot))
    sys.stdout.flush()


def main():
    scene = SCENES[sys.argv[1]]
    sys.stdout.write("\033[?1049h\033[?25l")
    osc("2;" + scene["title"])
    report(scene)
    signal.signal(signal.SIGWINCH, lambda *_: draw(scene))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    draw(scene)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\033[?1049l")


if __name__ == "__main__":
    main()
