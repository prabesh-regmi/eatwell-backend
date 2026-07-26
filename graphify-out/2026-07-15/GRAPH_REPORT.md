# Graph Report - eatwell-backend  (2026-07-15)

## Corpus Check
- 65 files · ~14,194 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 588 nodes · 2025 edges · 24 communities (21 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 99 edges (avg confidence: 0.53)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- EatWell Backend
- main.py
- eatwell-backend
- auth.py
- UserRepository
- User
- .__init__
- LocalStorageBackend
- __init__.py
- get_db
- Recipe
- weeks.py
- __init__.py
- admin_users.py
- LocalStorageBackend

## God Nodes (most connected - your core abstractions)
1. `User` - 149 edges
2. `get_db()` - 70 edges
3. `require_permissions()` - 58 edges
4. `Role` - 52 edges
5. `AuthService` - 39 edges
6. `auth_header()` - 35 edges
7. `ProgramRepository` - 30 edges
8. `ProgramService` - 29 edges
9. `get_settings()` - 26 edges
10. `EngagementService` - 26 edges

## Surprising Connections (you probably didn't know these)
- `test_recipe_hard_delete()` --indirect_call--> `Recipe`  [INFERRED]
  tests/test_content_engagement.py → app/models/entities.py
- `seed_demo()` --calls--> `hash_password()`  [EXTRACTED]
  scripts/seed_demo.py → app/core/security.py
- `test_register_rejects_duplicate_email()` --calls--> `hash_password()`  [EXTRACTED]
  tests/test_auth_edge.py → app/core/security.py
- `test_non_admin_cannot_create_invite()` --calls--> `hash_password()`  [EXTRACTED]
  tests/test_auth.py → app/core/security.py
- `test_reject_second_active_enrollment()` --calls--> `hash_password()`  [EXTRACTED]
  tests/test_auth.py → app/core/security.py

## Import Cycles
- None detected.

## Communities (24 total, 3 thin omitted)

### Community 0 - "EatWell Backend"
Cohesion: 0.40
Nodes (4): EatWell Backend, Migrations, Setup, Tests

### Community 1 - "main.py"
Cohesion: 0.08
Nodes (46): change_password(), _clear_refresh_cookie(), complete_profile(), forgot_password(), login(), logout(), me(), CurrentUser (+38 more)

### Community 4 - "auth.py"
Cohesion: 0.17
Nodes (28): ADMIN_PROGRAMS_MANAGE, assign_program_client(), assign_program_recipe(), create_program(), delete_program(), get_program(), list_programs(), Depends (+20 more)

### Community 5 - "UserRepository"
Cohesion: 0.15
Nodes (11): Recipe, Session, RecipeRepository, Session, Session, _auth_header(), Session, TestClient (+3 more)

### Community 6 - "User"
Cohesion: 0.08
Nodes (25): Enrollment, EnrollmentStatus, Program, ProgramClient, ProgramRecipe, datetime, StrEnum, RecipeAsset (+17 more)

### Community 7 - ".__init__"
Cohesion: 0.09
Nodes (31): list_favorites(), Depends, ENGAGEMENT_FAVORITES_RATINGS_NOTES, Session, toggle_favorite(), create_note(), delete_note(), list_notes() (+23 more)

### Community 8 - "LocalStorageBackend"
Cohesion: 0.09
Nodes (33): create_skill(), delete_skill(), get_skill(), list_skills(), ADMIN_SKILLS_TIPS_WRITE, CONTENT_SKILLS_TIPS_READ, Depends, Session (+25 more)

### Community 17 - "get_db"
Cohesion: 0.08
Nodes (56): ADMIN_RECIPES_WRITE, ADMIN_TRASH, alias, Any, accept_invitation(), create_invitation(), delete_invitation(), list_invitations() (+48 more)

### Community 18 - "Recipe"
Cohesion: 0.10
Nodes (52): User, auth_header(), TestClient, Additional API coverage: health, invites accept, programs clients, visibility., test_admin_enroll_user(), test_client_org_cannot_create_program(), test_health(), test_invite_invalid_token_404() (+44 more)

### Community 19 - "weeks.py"
Cohesion: 0.22
Nodes (18): _as_utc_date(), calendar_weeks(), CalendarWeek, current_week_index(), is_program_recipe_visible_for_user(), datetime, Calendar-week helpers for participant program pacing., Build week windows from join date (start of calendar day) for `number_of_weeks`. (+10 more)

### Community 22 - "admin_users.py"
Cohesion: 0.13
Nodes (22): ADMIN_USERS_MANAGE, delete_user(), enroll_user(), list_users(), Depends, Query, Session, update_user() (+14 more)

### Community 23 - "LocalStorageBackend"
Cohesion: 0.06
Nodes (37): get_file(), Depends, Session, Serve stored files for <img>/<video> tags (keys are unguessable UUID paths)., upload_file(), get_settings(), Settings, Base (+29 more)

## Knowledge Gaps
- **4 isolated node(s):** `eatwell-backend`, `Setup`, `Migrations`, `Tests`
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `Recipe` to `main.py`, `auth.py`, `UserRepository`, `User`, `.__init__`, `LocalStorageBackend`, `get_db`, `admin_users.py`, `LocalStorageBackend`?**
  _High betweenness centrality (0.379) - this node is a cross-community bridge._
- **Why does `Role` connect `main.py` to `auth.py`, `UserRepository`, `User`, `.__init__`, `LocalStorageBackend`, `get_db`, `Recipe`, `admin_users.py`, `LocalStorageBackend`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Why does `get_db()` connect `get_db` to `main.py`, `auth.py`, `.__init__`, `LocalStorageBackend`, `admin_users.py`, `LocalStorageBackend`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `User` (e.g. with `Base` and `Role`) actually correct?**
  _`User` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 37 inferred relationships involving `Role` (e.g. with `Enrollment` and `EnrollmentStatus`) actually correct?**
  _`Role` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `AuthService` (e.g. with `Settings` and `Role`) actually correct?**
  _`AuthService` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `eatwell-backend`, `Setup`, `Migrations` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._