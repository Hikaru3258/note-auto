#!/bin/bash
# 毎朝のネタ収集を実行するラッパースクリプト
# launchd から呼ばれる。フルパスで記述しているので PATH 不要。

PROJECT_DIR="$HOME/ai/claude/note-auto"
NOTE_AUTO="$PROJECT_DIR/.venv/bin/note-auto"
LOG="$PROJECT_DIR/data/research.log"

echo "=== $(date '+%Y-%m-%d %H:%M:%S') research start ===" >> "$LOG"
cd "$PROJECT_DIR" && "$NOTE_AUTO" research >> "$LOG" 2>&1
echo "=== $(date '+%Y-%m-%d %H:%M:%S') research end ===" >> "$LOG"
