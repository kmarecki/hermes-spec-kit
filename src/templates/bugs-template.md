# Bug Report: [FEATURE NAME]

**Feature**: specs/[###-feature-name]/
**Created**: [DATE]

> A bug's status lives in its entry and nowhere else: counts and the list by status are derived
> (`mcp_spec_kit_get_feature_state`, the close's Facts). New bugs are appended at the end of the
> log. Status rules: `spec-kit/references/evidence.md`; legacy `resolved` / `fixed` read as `claimed`.

## Bug Log

### BUG-001: [Short descriptive title]

- **Severity**: [critical/major/minor/trivial]
- **Security**: [no / yes — `compliance: baseline`: no exploit payload or secret here]
- **Area**: [spec section or component affected]
- **Description**: [What the bug is — observed vs expected behavior]
- **Steps to Reproduce**:
  1. [Step 1]
  2. [Step 2]
  3. [Step 3]
- **Actual Result**: [What currently happens]
- **Expected Result**: [What should happen]
- **Requires Clarification**: [ ] no / [ ] yes (if yes, run spec-kit-clarify before plan)
- **Plan Ref**: [Populated by plan phase — reference to plan.md fix section]
- **Status**: [open/in-progress/claimed/verified/superseded]
- **Evidence**: [set with `claimed` — `output:<path>`, `probe:<path>` under specs/[feature]/evidence/]
- **Verified-by**: [set with `verified` — `user` / `ci:<run-id>` / `review:<other-agent>`; never the implementing agent's own word]
