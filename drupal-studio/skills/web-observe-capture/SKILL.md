---
name: web-observe-capture
description: Headless browser observation and visual verification skill using the web-observe-capture MCP server. Captures viewport and regional screenshots, inspects rendered DOM geometry, and runs perceptual baseline diffing.
---

# Web Observe & Capture (`web-observe-capture`)

## Overview
This skill is the usage doctrine for the MCP server of the same name. The name appears under
both `mcp_servers` and `authorized_skills` by design; see AGENTS.md rule 8. Perform headless
browser observation, automated viewport screenshots, DOM bounding box geometry analysis, and
pixel-level perceptual diff comparisons for Drupal frontend theming and QA testing, using a
real Playwright driver.

## Activation Triggers
Activate this skill when:
- Verifying SDC component visual rendering across desktop, tablet, and mobile viewports.
- Running automated perceptual regression testing against baseline screenshots.
- Debugging CSS layout overflow, z-index collisions, or element invisibility.

## Input Contract (Draft-07 JSON Schema)
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "WebObserveCaptureInput",
  "type": "object",
  "required": ["url", "actor_type"],
  "additionalProperties": false,
  "properties": {
    "url": {"type": "string"},
    "actor_type": {"type": "string", "enum": ["anonymous", "ephemeral_account",
                    "preprovisioned_account"]},
    "actor_id": {"type": "string"},
    "selector": {"type": "string"},
    "baseline_path": {"type": "string"}
  }
}
```

## Output Contract (Draft-07 JSON Schema)

*Synchronized with AGENTS.md ENV-4: Encapsulated within `<handoff_payload>` as the `DrupalStudioHandoffPayload.output` payload.*
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "WebObserveCaptureOutput",
  "type": "object",
  "required": ["session_id", "artifacts"],
  "additionalProperties": false,
  "properties": {
    "session_id": {"type": "string"},
    "artifacts": {"type": "array", "items": {"type": "object"}}
  }
}
```

## Design-by-Contract (DbC)

### Preconditions (requires)
- Playwright must be accessible to the server process.
- An authenticated `actor_type` (`ephemeral_account`, `preprovisioned_account`) is never used
  against a production host. Only `anonymous` is permitted outside the dev-domain allowlist.

### Postconditions (ensures)
- Delivers a PNG screenshot at the viewport opened by `open_page_session`, which defaults to
  1280x720 (captureTools.ts:28-29). The postcondition cites the literal width and height
  actually passed.
- Every session opened by `open_page_session` is closed by `close_page_session`, on both the
  success and the failure path.

### Invariants
- `session_id`, returned by `open_page_session`, is required by every other capture/inspect
  tool call in this skill.

## Procedure
1. Open Page Session:
   - Call `web-observe-capture:open_page_session(url: <input.url>, wait_until:"networkidle",
     width:1280, height:720, actor_type: <input.actor_type>, actor_id: <input.actor_id>)`
2. Capture Full Page Screenshot:
   - Call `web-observe-capture:capture_full_page_screenshot(session_id: <session_id>)`
3. Capture Viewport Screenshot:
   - Call `web-observe-capture:capture_viewport_screenshot(session_id: <session_id>)`
4. Capture Region Screenshot:
   - Call `web-observe-capture:capture_region_screenshot(session_id: <session_id>,
     selector: <input.selector>)`
5. Inspect DOM Excerpt:
   - Call `web-observe-capture:inspect_dom_excerpt(session_id: <session_id>,
     selector: <input.selector>)`
6. Inspect Layout:
   - Call `web-observe-capture:inspect_layout(session_id: <session_id>,
     selectors: [<input.selector>])`
7. Capture Page Snapshot:
   - Call `web-observe-capture:capture_page_snapshot(session_id: <session_id>, max_nodes:100)`
8. Compare Screenshot Baseline:
   - Call `web-observe-capture:compare_screenshot_baseline(session_id: <session_id>, baseline_path: <input.baseline_path>)`
9. Close Page Session:
   - Call `web-observe-capture:close_page_session(session_id: <session_id>)`
   - REASONING: this step is mandatory on both the success and the failure path.

## Failure Modes
| Code | Trigger | Detection | Recovery | Terminal? |
|------|---------|-----------|----------|-----------|
| SESSION_OPEN_FAILURE | open_page_session errors or times out | Tool error | close_page_session then re-raise | yes |
| CAPTURE_FAILURE | Any capture_*/inspect_* call errors mid-session | Tool error | close_page_session then re-raise | yes |
| PROD_HOST_WITH_AUTH_ACTOR | actor_type is ephemeral_account/preprovisioned_account against a non-dev-domain URL | Invariant check against dev-domain allowlist | Reject request before open_page_session | yes |
| BASELINE_MISMATCH | compare_screenshot_baseline exceeds diff threshold | Tool output | Report diagnosis, close_page_session then re-raise | no |
