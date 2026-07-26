# Graph Report - eatwell-backend  (2026-07-26)

## Corpus Check
- 94 files · ~27,689 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 906 nodes · 3365 edges · 44 communities (35 shown, 9 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 143 edges (avg confidence: 0.57)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d3b9d6a1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- EatWell Backend
- main.py
- eatwell-backend
- admin_users.py
- LocalStorageBackend
- User
- Recipe
- LocalStorageBackend
- __init__.py
- get_db
- Recipe
- weeks.py
- __init__.py
- LocalStorageBackend
- ProgramRepository
- Recipe
- auth_header
- Tip
- test_api_misc.py
- security.py
- auth.py
- test_recipe_visibility.py
- User
- get_settings
- 0005_trash_retention.py
- UserRepository
- test_admin_users.py
- test_invitations_manage.py
- hash_password
- .__init__
- .copy_named
- EmailService
- .bind
- .__init__

## God Nodes (most connected - your core abstractions)
1. `User` - 310 edges
2. `auth_header()` - 97 edges
3. `get_db()` - 87 edges
4. `require_permissions()` - 74 edges
5. `Role` - 66 edges
6. `log_activity()` - 46 edges
7. `AuthService` - 43 edges
8. `RecipeService` - 35 edges
9. `TrashService` - 35 edges
10. `hash_password()` - 33 edges

## Surprising Connections (you probably didn't know these)
- `seed_program_clients_again()` --indirect_call--> `User`  [INFERRED]
  scripts/migrate_firestore/mappers/programs.py → app/models/entities.py
- `seed_programs()` --indirect_call--> `User`  [INFERRED]
  scripts/migrate_firestore/mappers/programs.py → app/models/entities.py
- `seed_program_clients_again()` --indirect_call--> `Program`  [INFERRED]
  scripts/migrate_firestore/mappers/programs.py → app/models/entities.py
- `test_existing_user_accepts_program_invite()` --indirect_call--> `Enrollment`  [INFERRED]
  tests/test_api_misc.py → app/models/entities.py
- `test_invite_register_login_me()` --indirect_call--> `Enrollment`  [INFERRED]
  tests/test_auth.py → app/models/entities.py

## Import Cycles
- None detected.

## Communities (44 total, 9 thin omitted)

### Community 0 - "EatWell Backend"
Cohesion: 0.33
Nodes (5): EatWell Backend, Firestore export migration, Migrations, Setup, Tests

### Community 1 - "main.py"
Cohesion: 0.13
Nodes (27): list_favorites(), Depends, ENGAGEMENT_FAVORITES_RATINGS_NOTES, Session, toggle_favorite(), create_note(), delete_note(), list_notes() (+19 more)

### Community 4 - "admin_users.py"
Cohesion: 0.33
Nodes (6): Depends, Session, upload_file(), AUTH_SESSION, File, UploadFile

### Community 5 - "LocalStorageBackend"
Cohesion: 0.46
Nodes (7): _add_audit_cols(), downgrade(), _ensure_audit_fks(), _has_column(), _has_table(), Add audit fields and activity_logs table.  Revision ID: 0004_activity_audit Revi, upgrade()

### Community 6 - "User"
Cohesion: 0.06
Nodes (107): ADMIN_PROGRAMS_MANAGE, change_password(), _clear_refresh_cookie(), complete_profile(), delete_account(), forgot_password(), login(), logout() (+99 more)

### Community 7 - "Recipe"
Cohesion: 0.07
Nodes (32): ADMIN_USERS_MANAGE, bulk_delete_users(), delete_user(), enroll_user(), list_users(), Depends, Query, Session (+24 more)

### Community 8 - "LocalStorageBackend"
Cohesion: 0.30
Nodes (14): hash_password(), Session, test_existing_user_accepts_program_invite(), _auth_header(), Session, TestClient, test_change_password(), test_guide_progress_upsert() (+6 more)

### Community 17 - "get_db"
Cohesion: 0.11
Nodes (32): ADMIN_RECIPES_WRITE, add_recipe_asset(), create_recipe(), delete_recipe_asset(), get_recipe(), hard_delete_recipe(), list_recipes(), list_visible_recipes() (+24 more)

### Community 18 - "Recipe"
Cohesion: 0.05
Nodes (119): PasswordResetToken, User, _hash_token(), auth_header(), Session, TestClient, Admin user search, role update, enroll, delete, and bulk-delete edges., test_admin_cannot_delete_self() (+111 more)

### Community 19 - "weeks.py"
Cohesion: 0.20
Nodes (22): _as_utc_date(), calendar_weeks(), CalendarWeek, current_week_index(), is_program_recipe_visible_for_user(), datetime, Calendar-week helpers for participant program pacing., Build week windows from join date (start of calendar day) for `number_of_weeks`. (+14 more)

### Community 23 - "LocalStorageBackend"
Cohesion: 0.18
Nodes (9): get_settings(), Settings, _make_engine(), configure_logging(), create_app(), lifespan(), _purge_trash_loop(), Path (+1 more)

### Community 24 - "ProgramRepository"
Cohesion: 0.14
Nodes (10): Enrollment, Program, ProgramClient, ProgramRecipe, ProgramRepository, Session, Backward-compatible entrypoint — prefer scripts/seed_demo.py., seed_admin() (+2 more)

### Community 25 - "Recipe"
Cohesion: 0.83
Nodes (3): downgrade(), _has_column(), upgrade()

### Community 26 - "auth_header"
Cohesion: 0.15
Nodes (23): get_trash_item(), hard_delete_trash_item(), list_trash(), ADMIN_TRASH, Depends, Query, Session, TrashItemType (+15 more)

### Community 27 - "Tip"
Cohesion: 0.07
Nodes (41): create_tip(), delete_tip(), hard_delete_tip(), ADMIN_SKILLS_TIPS_WRITE, ADMIN_TRASH, Depends, Session, restore_tip() (+33 more)

### Community 28 - "test_api_misc.py"
Cohesion: 0.12
Nodes (19): Base, ActivityLog, CreationSource, EnrollmentStatus, Favorite, GuideStatus, Note, StrEnum (+11 more)

### Community 29 - "security.py"
Cohesion: 0.20
Nodes (14): alias, create_access_token(), decode_token(), parse_subject(), Any, get_current_user(), get_refresh_session(), Depends (+6 more)

### Community 31 - "test_recipe_visibility.py"
Cohesion: 0.15
Nodes (11): Recipe, Session, RecipeRepository, Session, Session, _auth_header(), Session, TestClient (+3 more)

### Community 32 - "User"
Cohesion: 0.16
Nodes (10): get_file(), Serve stored files for <img>/<video> tags (keys are unguessable UUID paths)., get_storage(), LocalStorageBackend, Local disk storage. Swap for S3 by changing STORAGE_BACKEND., StorageBackend, StoredObject, BinaryIO (+2 more)

### Community 33 - "get_settings"
Cohesion: 0.12
Nodes (36): AssetStore, Copy storage-export files and decode base64 data-URIs into uploads/migrated/., admin_id(), firestore_ts_to_dt(), ms_to_dt(), datetime, Shared migration constants and time helpers., Parse Firestore timestamp dict {_seconds,_nanoseconds} or ms int. (+28 more)

### Community 34 - "0005_trash_retention.py"
Cohesion: 0.83
Nodes (3): downgrade(), _has_column(), upgrade()

### Community 36 - "test_admin_users.py"
Cohesion: 0.26
Nodes (18): MonkeyPatch, _png_bytes(), Path, TestClient, File upload and recipe asset CRUD / authorization coverage., test_get_missing_file_404(), test_invalid_asset_kind_rejected(), test_nutrition_assets_allow_multiple() (+10 more)

### Community 37 - "test_invitations_manage.py"
Cohesion: 0.45
Nodes (12): _cta_button(), _heading(), invitation_email(), _link_fallback(), _note(), _paragraph(), password_changed_email(), password_reset_email() (+4 more)

### Community 38 - "hash_password"
Cohesion: 0.36
Nodes (8): admin_user(), client(), client_org_user(), db_session(), participant_user(), program(), Session, TestClient

### Community 40 - ".copy_named"
Cohesion: 0.29
Nodes (7): content_type_for_name(), Path, Prefer storage-export filename; fall back to base64 data URI., Copy a storage-export file by filename into uploads/migrated/., Decode a data:image/...;base64,... URI when no storage file exists., _safe_filename(), StoredAsset

## Knowledge Gaps
- **5 isolated node(s):** `eatwell-backend`, `Setup`, `Migrations`, `Firestore export migration`, `Tests`
  These have ≤1 connection - possible missing edges or undocumented components.
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `Recipe` to `main.py`, `get_settings`, `admin_users.py`, `test_admin_users.py`, `User`, `Recipe`, `hash_password`, `LocalStorageBackend`, `get_db`, `ProgramRepository`, `auth_header`, `Tip`, `test_api_misc.py`, `security.py`, `test_recipe_visibility.py`?**
  _High betweenness centrality (0.501) - this node is a cross-community bridge._
- **Why does `Role` connect `User` to `get_settings`, `hash_password`, `Recipe`, `LocalStorageBackend`, `Recipe`, `ProgramRepository`, `Tip`, `test_api_misc.py`, `test_recipe_visibility.py`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **Why does `get_db()` connect `User` to `main.py`, `admin_users.py`, `hash_password`, `Recipe`, `get_db`, `auth_header`, `Tip`, `security.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `User` (e.g. with `Base` and `Role`) actually correct?**
  _`User` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Are the 44 inferred relationships involving `Role` (e.g. with `ActivityLog` and `CreationSource`) actually correct?**
  _`Role` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `eatwell-backend`, `Setup`, `Migrations` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12802275960170698 - nodes in this community are weakly interconnected._