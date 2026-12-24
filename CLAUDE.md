@PROJECT_INSTRUCTIONS.md

Knowledge is in knowledge/, task prompts in prompts/.
New campaign: copy templates/event_brief.yaml, fill it, then
  python3 scripts/validate_event.py <brief.yaml>
  python3 scripts/build_plan.py <brief.yaml> <out.xlsx>
Do not build the workbook while the validator reports an ERROR.
