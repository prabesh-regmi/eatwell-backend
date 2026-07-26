# Graph Report - eatwell-backend  (2026-07-24)

## Corpus Check
- 72 files · ~19,548 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 705 nodes · 2663 edges · 33 communities (30 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 125 edges (avg confidence: 0.56)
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
- Invitation
- LocalStorageBackend
- ProgramRepository
- Recipe
- auth.py
- Tip
- auth.py
- files.py
- Settings
- main.py
- 0005_trash_retention.py

## God Nodes (most connected - your core abstractions)
1. `User` - 237 edges
2. `get_db()` - 85 edges
3. `require_permissions()` - 73 edges
4. `Role` - 54 edges
5. `log_activity()` - 46 edges
6. `AuthService` - 41 edges
7. `auth_header()` - 40 edges
8. `RecipeService` - 35 edges
9. `TrashService` - 35 edges
10. `stamp_update()` - 33 edges

## Surprising Connections (you probably didn't know these)
- `test_recipe_hard_delete()` --indirect_call--> `Recipe`  [INFERRED]
  tests/test_content_engagement.py → app/models/entities.py
- `test_purge_expired_items()` --indirect_call--> `Recipe`  [INFERRED]
  tests/test_trash.py → app/models/entities.py
- `test_purge_skips_protected_recipes()` --indirect_call--> `Recipe`  [INFERRED]
  tests/test_trash.py → app/models/entities.py
- `test_purge_expired_items()` --indirect_call--> `Skill`  [INFERRED]
  tests/test_trash.py → app/models/entities.py
- `test_skill_hard_delete()` --indirect_call--> `Skill`  [INFERRED]
  tests/test_trash.py → app/models/entities.py

## Import Cycles
- None detected.

## Communities (33 total, 3 thin omitted)

### Community 0 - "EatWell Backend"
Cohesion: 0.40
Nodes (4): EatWell Backend, Migrations, Setup, Tests

### Community 1 - "main.py"
Cohesion: 0.08
Nodes (35): list_favorites(), Depends, ENGAGEMENT_FAVORITES_RATINGS_NOTES, Session, toggle_favorite(), create_note(), delete_note(), list_notes() (+27 more)

### Community 4 - "admin_users.py"
Cohesion: 0.16
Nodes (22): ADMIN_USERS_MANAGE, bulk_delete_users(), delete_user(), enroll_user(), list_users(), Depends, Query, Session (+14 more)

### Community 5 - "LocalStorageBackend"
Cohesion: 0.46
Nodes (7): _add_audit_cols(), downgrade(), _ensure_audit_fks(), _has_column(), _has_table(), Add audit fields and activity_logs table.  Revision ID: 0004_activity_audit Revi, upgrade()

### Community 6 - "User"
Cohesion: 0.09
Nodes (52): change_password(), _clear_refresh_cookie(), complete_profile(), delete_account(), forgot_password(), login(), logout(), me() (+44 more)

### Community 7 - "Recipe"
Cohesion: 0.15
Nodes (11): Recipe, Session, RecipeRepository, Session, Session, _auth_header(), Session, TestClient (+3 more)

### Community 8 - "LocalStorageBackend"
Cohesion: 0.11
Nodes (35): create_skill(), delete_skill(), get_skill(), hard_delete_skill(), list_skills(), ADMIN_SKILLS_TIPS_WRITE, ADMIN_TRASH, CONTENT_SKILLS_TIPS_READ (+27 more)

### Community 17 - "get_db"
Cohesion: 0.13
Nodes (32): ADMIN_RECIPES_WRITE, add_recipe_asset(), create_recipe(), delete_recipe_asset(), get_recipe(), hard_delete_recipe(), list_recipes(), list_visible_recipes() (+24 more)

### Community 18 - "Recipe"
Cohesion: 0.07
Nodes (82): hash_password(), User, admin_user(), auth_header(), client(), client_org_user(), db_session(), participant_user() (+74 more)

### Community 19 - "weeks.py"
Cohesion: 0.22
Nodes (18): _as_utc_date(), calendar_weeks(), CalendarWeek, current_week_index(), is_program_recipe_visible_for_user(), datetime, Calendar-week helpers for participant program pacing., Build week windows from join date (start of calendar day) for `number_of_weeks`. (+10 more)

### Community 22 - "Invitation"
Cohesion: 0.15
Nodes (5): Invitation, InvitationRepository, PasswordResetRepository, Session, _invite_accepted()

### Community 23 - "LocalStorageBackend"
Cohesion: 0.18
Nodes (7): LocalStorageBackend, Local disk storage. Swap for S3 by changing STORAGE_BACKEND., StorageBackend, StoredObject, BinaryIO, Path, Protocol

### Community 24 - "ProgramRepository"
Cohesion: 0.08
Nodes (30): Base, ActivityLog, Enrollment, EnrollmentStatus, Favorite, PasswordResetToken, Program, ProgramClient (+22 more)

### Community 25 - "Recipe"
Cohesion: 0.21
Nodes (27): ADMIN_PROGRAMS_MANAGE, assign_program_client(), assign_program_recipe(), create_program(), delete_program(), get_program(), list_programs(), Depends (+19 more)

### Community 26 - "auth.py"
Cohesion: 0.24
Nodes (15): alias, decode_token(), parse_subject(), Any, get_current_user(), get_refresh_session(), get_refresh_user_id(), Depends (+7 more)

### Community 27 - "Tip"
Cohesion: 0.09
Nodes (30): get_trash_item(), hard_delete_trash_item(), list_trash(), ADMIN_TRASH, Depends, Query, Session, TrashItemType (+22 more)

### Community 28 - "auth.py"
Cohesion: 0.33
Nodes (5): get_settings(), _make_engine(), create_access_token(), create_refresh_token(), verify_password()

### Community 29 - "files.py"
Cohesion: 0.20
Nodes (11): get_file(), Depends, Session, Serve stored files for <img>/<video> tags (keys are unguessable UUID paths)., upload_file(), get_storage(), AUTH_SESSION, File (+3 more)

### Community 30 - "Settings"
Cohesion: 0.29
Nodes (4): Settings, Session, EmailService, BaseSettings

### Community 31 - "main.py"
Cohesion: 0.52
Nodes (4): configure_logging(), create_app(), lifespan(), _purge_trash_loop()

### Community 34 - "0005_trash_retention.py"
Cohesion: 0.83
Nodes (3): downgrade(), _has_column(), upgrade()

## Knowledge Gaps
- **4 isolated node(s):** `eatwell-backend`, `Setup`, `Migrations`, `Tests`
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `Recipe` to `main.py`, `admin_users.py`, `User`, `Recipe`, `LocalStorageBackend`, `get_db`, `Invitation`, `ProgramRepository`, `Recipe`, `auth.py`, `Tip`, `auth.py`, `files.py`?**
  _High betweenness centrality (0.456) - this node is a cross-community bridge._
- **Why does `Role` connect `User` to `main.py`, `admin_users.py`, `Recipe`, `Recipe`, `Invitation`, `ProgramRepository`, `Recipe`, `Tip`, `auth.py`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Why does `get_db()` connect `get_db` to `main.py`, `admin_users.py`, `User`, `LocalStorageBackend`, `Recipe`, `Recipe`, `auth.py`, `Tip`, `auth.py`, `files.py`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `User` (e.g. with `Base` and `Role`) actually correct?**
  _`User` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Are the 39 inferred relationships involving `Role` (e.g. with `ActivityLog` and `Enrollment`) actually correct?**
  _`Role` has 39 INFERRED edges - model-reasoned connections that need verification._
- **What connects `eatwell-backend`, `Setup`, `Migrations` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08243727598566308 - nodes in this community are weakly interconnected._