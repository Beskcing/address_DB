---
name: "finishing-a-development-branch"
description: "Use when implementation is complete, all tests pass, and you need to decide how to integrate the work. Guides merge, PR, or cleanup."
---

# Finishing a Development Branch

## Overview

Guide completion of development work by presenting clear options and handling chosen workflow.

**Core principle:** Verify tests → Present options → Execute choice → Clean up.

**Announce at start:** "I'm using the finishing-a-development-branch skill to complete this work."

## The Process

### Step 1: Verify Tests

**Before presenting options, verify tests pass:**

```bash
# Run project's test suite
npm test / cargo test / pytest / go test ./...
```

**If tests fail:** Stop. Don't proceed to Step 2.
**If tests pass:** Continue to Step 2.

### Step 2: Determine Base Branch

Check current branch against main/master.

### Step 3: Present Options

Present exactly these 4 options:

```
Implementation complete. What would you like to do?
1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)
4. Discard this work
Which option?
```

### Step 4: Execute Choice

#### Option 1: Merge Locally
Switch to base branch, merge feature branch, verify tests, delete feature branch.

#### Option 2: Push and Create PR
Push branch, create PR with summary and test plan.

#### Option 3: Keep As-Is
Report branch name. Don't cleanup.

#### Option 4: Discard
Require typed "discard" confirmation before deleting.

### Step 5: Cleanup

For Options 1, 2, 4: Clean up worktree if applicable.
For Option 3: Keep worktree.

## Red Flags

**Never:**
- Proceed with failing tests
- Merge without verifying tests on result
- Delete work without confirmation
- Force-push without explicit request
