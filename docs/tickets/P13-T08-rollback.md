# P13-T08 - Rollback and Recovery

## Goal

A change that did not help must not stay. Otherwise, after ten incidents nobody knows why the system looks the way it does.

| Action | Way back |
|---|---|
| SCALE | The old CPU limit |
| RESTART | None. A restart cannot be undone, so it ends as FAILED and tells the operators |

Before each action, the state of the container is saved in the remediation (pattern **Memento**). Going back uses this saved value and does not calculate it: `x * 1.5 / 1.5` would be wrong if somebody else has changed it.

## If going back fails

It is tried again every 5 seconds for 10 minutes. Setting the same value twice does no harm. After that: FAILED, a notification, and the reason in the timeline.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "taken_back or taking_back"
```

## Known limits

- If a person changes the CPU limit during these 10 minutes, going back overwrites it.
- Going back to an older version of the shop is not possible yet. It needs images with version numbers, which come with the registry in Phase 14.
