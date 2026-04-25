#!/usr/bin/env bash
# test-hooks.sh
# Layer 1 testing: pipe mock JSON to hook scripts and verify exit codes.
# No database or MCP server required.
#
# Usage: bash test-hooks.sh

set -uo pipefail
cd "$(dirname "$0")"

PASS=0
FAIL=0

run_test() {
    local label="$1"
    local json="$2"
    local script="$3"
    local expected_exit="$4"

    actual_output=$(echo "$json" | python3 "$script" 2>&1)
    actual_exit=$?

    if [ "$actual_exit" = "$expected_exit" ]; then
        echo "  PASS  $label"
        PASS=$((PASS + 1))
    else
        echo "  FAIL  $label"
        echo "        expected exit $expected_exit, got $actual_exit"
        [ -n "$actual_output" ] && echo "        output: $actual_output"
        FAIL=$((FAIL + 1))
    fi
}

check_json_field() {
    local label="$1"
    local json_input="$2"
    local script="$3"
    local jq_expr="$4"
    local expected_value="$5"

    actual=$(echo "$json_input" | python3 "$script" 2>&1 | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data$jq_expr)
except Exception as e:
    print(f'PARSE_ERROR: {e}')
")
    if [ "$actual" = "$expected_value" ]; then
        echo "  PASS  $label"
        PASS=$((PASS + 1))
    else
        echo "  FAIL  $label"
        echo "        expected '$expected_value', got '$actual'"
        FAIL=$((FAIL + 1))
    fi
}

echo ""
echo "============================================"
echo " Expense system — hook isolation tests"
echo "============================================"
echo ""

# -----------------------------------------------
echo "--- check-receipt.py ---"
echo ""

run_test "amount > \$25, no receipt → deny (exit 2)" \
    '{"tool_input": {"amount": 45.00, "receipt_provided": false}}' \
    ".claude/hooks/check-receipt.py" "2"

run_test "amount > \$25, receipt present → allow (exit 0)" \
    '{"tool_input": {"amount": 45.00, "receipt_provided": true}}' \
    ".claude/hooks/check-receipt.py" "0"

run_test "amount <= \$25, no receipt → allow (exit 0)" \
    '{"tool_input": {"amount": 24.99, "receipt_provided": false}}' \
    ".claude/hooks/check-receipt.py" "0"

run_test "amount exactly \$25.00 → allow (boundary: threshold is >25)" \
    '{"tool_input": {"amount": 25.00, "receipt_provided": false}}' \
    ".claude/hooks/check-receipt.py" "0"

run_test "amount exactly \$25.01, no receipt → deny" \
    '{"tool_input": {"amount": 25.01, "receipt_provided": false}}' \
    ".claude/hooks/check-receipt.py" "2"

run_test "missing amount field → allow (defaults to 0)" \
    '{"tool_input": {"receipt_provided": false}}' \
    ".claude/hooks/check-receipt.py" "0"

# Check that denied response contains the right decision field
echo ""
echo "--- check-receipt.py output format ---"
echo ""
DENY_JSON=$(echo '{"tool_input": {"amount": 45.00, "receipt_provided": false}}' \
    | python3 .claude/hooks/check-receipt.py 2>&1 || true)
if echo "$DENY_JSON" | python3 -c "
import sys, json
data = json.load(sys.stdin)
assert data['hookSpecificOutput']['permissionDecision'] == 'deny'
assert 'receipt' in data['hookSpecificOutput']['permissionDecisionReason'].lower()
" 2>/dev/null; then
    echo "  PASS  deny response contains correct permissionDecision and reason"
    PASS=$((PASS + 1))
else
    echo "  FAIL  deny response format is wrong"
    echo "        got: $DENY_JSON"
    FAIL=$((FAIL + 1))
fi

# -----------------------------------------------
echo ""
echo "--- check-total.py (SQLite, seeded DB) ---"
echo ""

# Create a temporary SQLite database for hook testing
TEST_DB=$(mktemp /tmp/expense-test-XXXXXX.db)
trap "rm -f $TEST_DB" EXIT

python3 - "$TEST_DB" <<'SEED'
import sqlite3, sys
conn = sqlite3.connect(sys.argv[1])
conn.executescript("""
    CREATE TABLE expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id TEXT NOT NULL,
        date TEXT NOT NULL,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        description TEXT NOT NULL,
        receipt_provided INTEGER NOT NULL DEFAULT 0,
        receipt_url TEXT,
        status TEXT NOT NULL DEFAULT 'pending_receipt',
        approval_requested_at TEXT,
        vp_notified INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    );
""")
# Seed: alice has $230 approved this month
conn.execute("""
    INSERT INTO expenses VALUES
    (1,'alice',date('now'),230.00,'client_meals','Seed expense',1,NULL,'approved',NULL,0,datetime('now'))
""")
conn.commit()
conn.close()
SEED

# alice + $30 = $260 total → should inject context (exit 0, but with additionalContext)
OUTPUT=$(DATABASE_URL="$TEST_DB" \
    echo '{"tool_input": {"employee_id": "alice", "amount": 30.00}}' \
    | DATABASE_URL="$TEST_DB" python3 .claude/hooks/check-total.py 2>&1)
EXIT=$?

if [ "$EXIT" = "0" ]; then
    echo "  PASS  hook exits 0 (PostToolUse never blocks)"
    PASS=$((PASS + 1))
else
    echo "  FAIL  hook should always exit 0, got $EXIT"
    FAIL=$((FAIL + 1))
fi

if echo "$OUTPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
ctx = data['hookSpecificOutput']['additionalContext']
assert 'POLICY THRESHOLD' in ctx
assert 'vp-approver' in ctx
" 2>/dev/null; then
    echo "  PASS  context injected when total > \$250"
    PASS=$((PASS + 1))
else
    echo "  FAIL  expected additionalContext for total > \$250"
    echo "        got: $OUTPUT"
    FAIL=$((FAIL + 1))
fi

# bob has $100 → adding $50 = $150, should NOT inject context
python3 - "$TEST_DB" <<'SEED2'
import sqlite3, sys
conn = sqlite3.connect(sys.argv[1])
conn.execute("""
    INSERT INTO expenses VALUES
    (2,'bob',date('now'),100.00,'team_events','Bob seed',1,NULL,'approved',NULL,0,datetime('now'))
""")
conn.commit()
conn.close()
SEED2

OUTPUT2=$(DATABASE_URL="$TEST_DB" \
    echo '{"tool_input": {"employee_id": "bob", "amount": 50.00}}' \
    | DATABASE_URL="$TEST_DB" python3 .claude/hooks/check-total.py 2>&1)

if [ -z "$OUTPUT2" ]; then
    echo "  PASS  no context injected when total <= \$250"
    PASS=$((PASS + 1))
else
    echo "  FAIL  unexpected output for total <= \$250"
    echo "        got: $OUTPUT2"
    FAIL=$((FAIL + 1))
fi

# -----------------------------------------------
echo ""
echo "============================================"
printf " Results: %d passed" "$PASS"
if [ "$FAIL" -gt 0 ]; then
    printf ", %d FAILED\n" "$FAIL"
    echo "============================================"
    echo ""
    exit 1
else
    printf ", 0 failed\n"
    echo "============================================"
    echo ""
    exit 0
fi
