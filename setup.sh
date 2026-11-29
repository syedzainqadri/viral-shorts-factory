#!/usr/bin/env bash
set -euo pipefail

# Bootstrap Viral Shorts Factory in the current workspace.
# Usage: bash setup.sh [--workspace /path/to/workspace] [--skip-engine-deps]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${PWD}"
SKIP_ENGINE_DEPS=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace)
      WORKSPACE="$2"
      shift 2
      ;;
    --skip-engine-deps)
      SKIP_ENGINE_DEPS=1
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
  esac
done

# If invoked from inside .agents/skills/viral-shorts-factory, default workspace to repo root
if [[ "$WORKSPACE" == */.agents/skills/viral-shorts-factory ]]; then
  WORKSPACE="$(cd "$WORKSPACE/../../.." && pwd)"
fi

echo "🚀 Setting up Viral Shorts Factory in workspace: $WORKSPACE"

# 1. Install/link bundled faceless-shorts engine into .agents/skills/faceless-shorts
SKILLS_DIR="$WORKSPACE/.agents/skills"
mkdir -p "$SKILLS_DIR"

if [[ ! -e "$SKILLS_DIR/faceless-shorts" ]]; then
  if [[ -d "$SCRIPT_DIR/engine/faceless-shorts" ]]; then
    ln -s "$SCRIPT_DIR/engine/faceless-shorts" "$SKILLS_DIR/faceless-shorts"
    echo "✅ Linked bundled faceless-shorts engine -> $SKILLS_DIR/faceless-shorts"
  else
    echo "⚠️  Bundled engine/faceless-shorts not found." >&2
  fi
else
  echo "✅ faceless-shorts already present at $SKILLS_DIR/faceless-shorts"
fi

# 2. Link this skill if cloned standalone as workspace root
if [[ ! -e "$SKILLS_DIR/viral-shorts-factory" ]] && [[ "$SCRIPT_DIR" != "$SKILLS_DIR/viral-shorts-factory" ]]; then
  ln -s "$SCRIPT_DIR" "$SKILLS_DIR/viral-shorts-factory"
  echo "✅ Linked viral-shorts-factory skill -> $SKILLS_DIR/viral-shorts-factory"
fi

# 3. Copy schedule_config.json template if missing
if [[ ! -f "$WORKSPACE/schedule_config.json" ]]; then
  cp "$SCRIPT_DIR/templates/schedule_config.template.json" "$WORKSPACE/schedule_config.json"
  echo "✅ Created $WORKSPACE/schedule_config.json from template (edit niches, styles, and timezone)"
else
  echo "ℹ️  $WORKSPACE/schedule_config.json already exists; leaving untouched"
fi

# 4. Install rendering engine dependencies (Kokoro TTS, Whisper, headless Chrome capture)
if [[ "$SKIP_ENGINE_DEPS" -eq 0 ]] && [[ -f "$SKILLS_DIR/faceless-shorts/scripts/setup.sh" ]]; then
  echo "🔧 Installing faceless-shorts rendering engine dependencies..."
  bash "$SKILLS_DIR/faceless-shorts/scripts/setup.sh"
fi

echo ""
echo "🎉 Setup complete!"
echo "Next steps:"
echo "  1. Edit $WORKSPACE/schedule_config.json with your niches, styles, voices, and timezone."
echo "  2. (Optional) For direct YouTube uploads: pip install -r $SCRIPT_DIR/requirements.txt"
echo "  3. Ask your AI agent to run a daily batch or register cron automation with:"
echo "     python3 $SCRIPT_DIR/scripts/install_automation.py --config $WORKSPACE/schedule_config.json --workspace \"$WORKSPACE\" --slug daily-viral-shorts --name \"Daily Viral Shorts Batch\""
