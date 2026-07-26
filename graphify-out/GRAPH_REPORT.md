# Graph Report - eatwell-backend  (2026-07-25)

## Corpus Check
- 93 files · ~26,863 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 891 nodes · 3324 edges · 40 communities (34 shown, 6 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 143 edges (avg confidence: 0.57)
- Token cost: 0 input · 0 output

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
- `_enroll_and_set_joined()` --indirect_call--> `Enrollment`  [INFERRED]
  tests/test_recipe_visibility.py → app/models/entities.py

## Import Cycles
- None detected.

## Communities (40 total, 6 thin omitted)

### Community 0 - "EatWell Backend"
Cohesion: 0.33
Nodes (5): EatWell Backend, Firestore export migration, Migrations, Setup, Tests

### Community 1 - "main.py"
Cohesion: 0.08
Nodes (36): list_favorites(), Depends, ENGAGEMENT_FAVORITES_RATINGS_NOTES, Session, toggle_favorite(), create_note(), delete_note(), list_notes() (+28 more)

### Community 4 - "admin_users.py"
Cohesion: 0.11
Nodes (42): Depends, Session, upload_file(), create_skill(), delete_skill(), get_skill(), hard_delete_skill(), list_skills() (+34 more)

### Community 5 - "LocalStorageBackend"
Cohesion: 0.46
Nodes (7): _add_audit_cols(), downgrade(), _ensure_audit_fks(), _has_column(), _has_table(), Add audit fields and activity_logs table.  Revision ID: 0004_activity_audit Revi, upgrade()

### Community 6 - "User"
Cohesion: 0.06
Nodes (61): change_password(), _clear_refresh_cookie(), complete_profile(), delete_account(), forgot_password(), login(), logout(), me() (+53 more)

### Community 7 - "Recipe"
Cohesion: 0.14
Nodes (25): ADMIN_USERS_MANAGE, bulk_delete_users(), delete_user(), enroll_user(), list_users(), Depends, Query, Session (+17 more)

### Community 8 - "LocalStorageBackend"
Cohesion: 0.18
Nodes (22): Base, ActivityLog, CreationSource, Enrollment, EnrollmentStatus, GuideStatus, datetime, StrEnum (+14 more)

### Community 17 - "get_db"
Cohesion: 0.14
Nodes (31): ADMIN_RECIPES_WRITE, add_recipe_asset(), create_recipe(), delete_recipe_asset(), get_recipe(), hard_delete_recipe(), list_recipes(), list_visible_recipes() (+23 more)

### Community 18 - "Recipe"
Cohesion: 0.16
Nodes (26): PasswordResetToken, _hash_token(), Session, TestClient, Auth edge cases: login, profile, logout, forgot/reset, me without token., test_change_password_requires_different_new(), test_complete_profile(), test_complete_profile_validation() (+18 more)

### Community 19 - "weeks.py"
Cohesion: 0.20
Nodes (22): _as_utc_date(), calendar_weeks(), CalendarWeek, current_week_index(), is_program_recipe_visible_for_user(), datetime, Calendar-week helpers for participant program pacing., Build week windows from join date (start of calendar day) for `number_of_weeks`. (+14 more)

### Community 23 - "LocalStorageBackend"
Cohesion: 0.07
Nodes (36): get_settings(), Settings, _make_engine(), configure_logging(), create_app(), lifespan(), _purge_trash_loop(), Session (+28 more)

### Community 24 - "ProgramRepository"
Cohesion: 0.09
Nodes (36): ADMIN_PROGRAMS_MANAGE, assign_program_client(), assign_program_recipe(), create_program(), delete_program(), get_program(), list_programs(), Depends (+28 more)

### Community 25 - "Recipe"
Cohesion: 0.83
Nodes (3): downgrade(), _has_column(), upgrade()

### Community 26 - "auth_header"
Cohesion: 0.25
Nodes (20): auth_header(), Session, TestClient, Skills, tips, favorites, ratings, notes, and admin user management., test_admin_users_search_and_role_update(), test_favorite_toggle_and_list(), test_favorite_toggle_idempotent_cycle(), test_invite_public_get() (+12 more)

### Community 27 - "Tip"
Cohesion: 0.06
Nodes (51): get_trash_item(), hard_delete_trash_item(), list_trash(), ADMIN_TRASH, Depends, Query, Session, TrashItemType (+43 more)

### Community 28 - "test_api_misc.py"
Cohesion: 0.21
Nodes (21): User, Session, TestClient, Additional API coverage: health, invites accept, programs clients, visibility., test_admin_cannot_accept_program_invite(), test_admin_enroll_user(), test_client_org_cannot_create_program(), test_existing_user_accepts_program_invite() (+13 more)

### Community 29 - "security.py"
Cohesion: 0.11
Nodes (29): alias, get_file(), Serve stored files for <img>/<video> tags (keys are unguessable UUID paths)., has_permission(), Permission, permissions_for_role(), StrEnum, create_access_token() (+21 more)

### Community 31 - "test_recipe_visibility.py"
Cohesion: 0.32
Nodes (18): _assign_recipe(), _create_recipe(), _enroll_and_set_joined(), datetime, Session, TestClient, API coverage for week-gated (USER) and program-full (CLIENT) recipe visibility., test_admin_visible_returns_full_catalog() (+10 more)

### Community 32 - "User"
Cohesion: 0.29
Nodes (11): TestClient, Program delete, recipe week patch, and assignment edge cases., test_assign_unknown_client_404(), test_assign_unknown_recipe_404(), test_assign_week_exceeds_program_length(), test_client_cannot_manage_programs(), test_delete_missing_program_404(), test_delete_program() (+3 more)

### Community 33 - "get_settings"
Cohesion: 0.08
Nodes (47): AssetStore, content_type_for_name(), Path, Copy storage-export files and decode base64 data-URIs into uploads/migrated/., Prefer storage-export filename; fall back to base64 data URI., Copy a storage-export file by filename into uploads/migrated/., Decode a data:image/...;base64,... URI when no storage file exists., _safe_filename() (+39 more)

### Community 34 - "0005_trash_retention.py"
Cohesion: 0.83
Nodes (3): downgrade(), _has_column(), upgrade()

### Community 36 - "test_admin_users.py"
Cohesion: 0.25
Nodes (13): Session, TestClient, Admin user search, role update, enroll, delete, and bulk-delete edges., test_admin_cannot_delete_self(), test_admin_delete_user(), test_admin_search_pagination(), test_bulk_delete_empty_selection(), test_bulk_delete_rejects_self() (+5 more)

### Community 37 - "test_invitations_manage.py"
Cohesion: 0.28
Nodes (12): Session, TestClient, Invitation list, delete, expiry, and reuse edge cases., test_cannot_delete_email_invitation(), test_delete_missing_invitation_404(), test_delete_open_invitation_then_token_404(), test_double_accept_email_invite_conflicts(), test_expired_invitation_gone() (+4 more)

### Community 38 - "hash_password"
Cohesion: 0.33
Nodes (9): hash_password(), admin_user(), client(), client_org_user(), db_session(), participant_user(), program(), Session (+1 more)

## Knowledge Gaps
- **5 isolated node(s):** `eatwell-backend`, `Setup`, `Migrations`, `Firestore export migration`, `Tests`
  These have ≤1 connection - possible missing edges or undocumented components.
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `test_api_misc.py` to `User`, `main.py`, `get_settings`, `admin_users.py`, `test_admin_users.py`, `User`, `Recipe`, `LocalStorageBackend`, `hash_password`, `test_invitations_manage.py`, `get_db`, `Recipe`, `LocalStorageBackend`, `ProgramRepository`, `auth_header`, `Tip`, `security.py`, `test_recipe_visibility.py`?**
  _High betweenness centrality (0.507) - this node is a cross-community bridge._
- **Why does `Role` connect `User` to `main.py`, `get_settings`, `test_admin_users.py`, `test_invitations_manage.py`, `hash_password`, `Recipe`, `LocalStorageBackend`, `get_db`, `Recipe`, `ProgramRepository`, `auth_header`, `Tip`, `test_api_misc.py`, `security.py`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Why does `get_db()` connect `admin_users.py` to `main.py`, `User`, `Recipe`, `hash_password`, `get_db`, `LocalStorageBackend`, `ProgramRepository`, `Tip`, `security.py`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `User` (e.g. with `Base` and `Role`) actually correct?**
  _`User` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Are the 44 inferred relationships involving `Role` (e.g. with `ActivityLog` and `CreationSource`) actually correct?**
  _`Role` has 44 INFERRED edges - model-reasoned connections that need verification._
- **What connects `eatwell-backend`, `Setup`, `Migrations` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0773405698778833 - nodes in this community are weakly interconnected._