# Trade marketing project (Claude)

Internal and confidential: contains costs from real campaigns. Keep the repo private.

## Use on claude.ai
1. Create a Project.
2. Paste PROJECT_INSTRUCTIONS.md (below the line) into Instructions.
3. Upload everything in knowledge/, prompts/ and templates/event_brief.yaml.
4. Start a chat with a prompt from prompts/.

## Use with Claude Code
Open this folder; CLAUDE.md loads the rules. Scripts need Python 3 with pyyaml and openpyxl.

    python3 scripts/validate_event.py examples/dalba_hasaki.yaml
    python3 scripts/build_plan.py examples/dalba_hasaki.yaml plan.xlsx --draft

## Layout
- knowledge/  rules, mechanics, budget, POSM, content, operations, QA, case studies, source issues
- prompts/    six task prompts
- templates/  blank event brief
- scripts/    brief validator, workbook builder
- examples/   one filled brief
