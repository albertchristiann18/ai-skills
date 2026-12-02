#!/bin/bash
# Read JSON data that Claude Code sends to stdin
input=$(cat)

# Extract fields using jq
MODEL=$(echo "$input" | jq -r '.model.display_name // "Unknown Model"')
MAX_CTX=$(echo "$input" | jq -r '.context_window.context_window_size // 0')
IN_TOKENS=$(echo "$input" | jq -r '.context_window.total_input_tokens // 0')
OUT_TOKENS=$(echo "$input" | jq -r '.context_window.total_output_tokens // 0')
CTX_PCT=$(echo "$input" | jq -r '.context_window.used_percentage // 0' | cut -d. -f1)

# Extract rate limits
SESS_PCT=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // 0' | cut -d. -f1)
WEEK_PCT=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // 0' | cut -d. -f1)

# Reset timestamps (unix epoch seconds; may be null when rate limits don't apply)
SESS_RESET=$(echo "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')
WEEK_RESET=$(echo "$input" | jq -r '.rate_limits.seven_day.resets_at // empty')

# Get current git branch
BRANCH=$(git branch --show-current 2>/dev/null)
if [ -z "$BRANCH" ]; then
    BRANCH="no-git"
fi

TOTAL_TOKENS=$((IN_TOKENS + OUT_TOKENS))

# Format large token numbers (e.g., 150000 -> 150K)
format_number() {
    local num=$1
    if [ "$num" -ge 1000000 ]; then
        echo "$((num / 1000000))M"
    elif [ "$num" -ge 1000 ]; then
        echo "$((num / 1000))K"
    else
        echo "$num"
    fi
}

FMT_TOTAL=$(format_number $TOTAL_TOKENS)
FMT_MAX=$(format_number $MAX_CTX)

# Wall-clock time for an epoch, BSD date (macOS) with GNU fallback
clock_at() {
    local epoch=$1 fmt=$2
    date -r "$epoch" "+$fmt" 2>/dev/null || date -d "@$epoch" "+$fmt" 2>/dev/null
}

# "resets 18:30 (2h 15m)" for a reset epoch; empty string when unknown
format_reset() {
    local epoch=$1
    case "$epoch" in
        ''|null|*[!0-9]*) echo ""; return ;;
    esac
    [ "$epoch" -le 0 ] && { echo ""; return; }

    local now remaining d h m when rel
    now=$(date +%s)
    remaining=$((epoch - now))

    if [ "$remaining" -le 0 ]; then
        echo "resets now"
        return
    fi

    d=$((remaining / 86400))
    h=$(((remaining % 86400) / 3600))
    m=$(((remaining % 3600) / 60))

    if [ "$d" -gt 0 ]; then
        rel="${d}d ${h}h"
        when=$(clock_at "$epoch" "%a %H:%M")
    elif [ "$h" -gt 0 ]; then
        rel="${h}h ${m}m"
        when=$(clock_at "$epoch" "%H:%M")
    else
        rel="${m}m"
        when=$(clock_at "$epoch" "%H:%M")
    fi

    echo "resets ${when} (${rel})"
}

SESS_RESET_TXT=$(format_reset "$SESS_RESET")
WEEK_RESET_TXT=$(format_reset "$WEEK_RESET")
[ -n "$SESS_RESET_TXT" ] && SESS_RESET_TXT=" · $SESS_RESET_TXT"
[ -n "$WEEK_RESET_TXT" ] && WEEK_RESET_TXT=" · $WEEK_RESET_TXT"

# Helper function to generate a text progress bar
make_bar() {
    local pct=$1
    local bar_width=10
    local filled=$(( (pct * bar_width) / 100 ))
    local bar=""
    for ((i=0; i<bar_width; i++)); do
        if [ $i -lt $filled ]; then
            bar="${bar}█"
        else
            bar="${bar}░"
        fi
    done
    echo "$bar"
}

CTX_BAR=$(make_bar $CTX_PCT)
SESS_BAR=$(make_bar $SESS_PCT)
WEEK_BAR=$(make_bar $WEEK_PCT)

# Line 1: Model, Git Branch, and Context Window
echo "[$MODEL] 🌿 $BRANCH | Ctx: $FMT_TOTAL/$FMT_MAX [$CTX_BAR] ${CTX_PCT}%"

# Line 2: Rate Limits (Current Session & Weekly) with reset times
echo "⏳ Session Limit: [$SESS_BAR] ${SESS_PCT}% used${SESS_RESET_TXT} | 🗓️ Weekly Limit: [$WEEK_BAR] ${WEEK_PCT}% used${WEEK_RESET_TXT}"
