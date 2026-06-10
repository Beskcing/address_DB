---
name: "requesting-code-review"
description: "Use when completing tasks, implementing major features, or before merging. Reviews code against plan and requirements to catch issues."
---

# Requesting Code Review

Catch issues before they cascade.

**Core principle:** Review early, review often.

## When to Request Review

**Mandatory:**
- After completing major feature
- Before merge to main
- After fixing complex bug

**Optional but valuable:**
- When stuck (fresh perspective)
- Before refactoring (baseline check)

## Review Process

### 1. Prepare Context

Gather what was implemented and what the requirements are.

### 2. Review Against Criteria

Check for:

| Category | What to Check |
|----------|---------------|
| **Correctness** | Does it meet requirements? Edge cases handled? |
| **Quality** | Clean code? Follows project patterns? Proper error handling? |
| **Testing** | Tests exist? Cover edge cases? Actually test behavior? |
| **Security** | Input validation? Authentication checks? SQL injection? |
| **Performance** | N+1 queries? Unnecessary allocations? Caching? |

### 3. Classify Issues

| Severity | Action |
|----------|--------|
| **Critical** | Must fix before proceeding - correctness or security issue |
| **Important** | Should fix - quality or maintainability concern |
| **Minor** | Note for later - style or preference |

### 4. Act on Feedback

- Fix Critical issues immediately
- Fix Important issues before proceeding
- Note Minor issues for later
- Push back if reviewer is wrong (with reasoning)
