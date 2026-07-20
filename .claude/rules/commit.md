---
paths:
  - "mini-erp-backend/**"
  - "mini-erp-frontend/**"
---

# Commit rules

- All commits are sole-authored by Albert Christian. **Never** append `Co-Authored-By: Claude` or any attribution trailer.
- Messages: concise, imperative, present-tense. No trailers.
- **Git topology:** `mini-erp-backend/` and `mini-erp-frontend/` are nested git repos tracked as gitlinks by the outer repo. Commit inside the sub-repo first, then record it in the outer repo with `chore: bump mini-erp-<side> — <summary>`.
- Every completed phase = one commit unit: sub-repo code commit(s) → outer gitlink bump + `PRODUCT.md` tracker update. Never commit code without the tracker update; never update the tracker without the code.
