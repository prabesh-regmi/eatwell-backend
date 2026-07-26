from enum import StrEnum


class Role(StrEnum):
    ADMIN = "ADMIN"
    USER = "USER"
    CLIENT = "CLIENT"


class Permission(StrEnum):
    AUTH_SESSION = "auth:session"
    PROFILE_READ_UPDATE_SELF = "profile:read/update.self"
    HOME_PARTICIPANT = "home:participant"
    RECIPES_READ_WEEK_GATED = "recipes:read.week_gated"
    RECIPES_READ_PROGRAM_FULL = "recipes:read.program_full"
    RECIPES_READ_CATALOG = "recipes:read.catalog"
    CONTENT_SKILLS_TIPS_READ = "content:skills_tips.read"
    ENGAGEMENT_FAVORITES_RATINGS_NOTES = "engagement:favorites_ratings_notes"
    ADMIN_USERS_MANAGE = "admin:users.manage"
    ADMIN_CLIENTS_MANAGE = "admin:clients.manage"
    ADMIN_PROGRAMS_MANAGE = "admin:programs.manage"
    ADMIN_RECIPES_WRITE = "admin:recipes.write"
    ADMIN_SKILLS_TIPS_WRITE = "admin:skills_tips.write"
    ADMIN_TRASH = "admin:trash"
    INVITES_CREATE = "invites:create"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.ADMIN: frozenset(
        {
            Permission.AUTH_SESSION,
            Permission.PROFILE_READ_UPDATE_SELF,
            Permission.RECIPES_READ_CATALOG,
            Permission.CONTENT_SKILLS_TIPS_READ,
            Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES,
            Permission.ADMIN_USERS_MANAGE,
            Permission.ADMIN_CLIENTS_MANAGE,
            Permission.ADMIN_PROGRAMS_MANAGE,
            Permission.ADMIN_RECIPES_WRITE,
            Permission.ADMIN_SKILLS_TIPS_WRITE,
            Permission.ADMIN_TRASH,
            Permission.INVITES_CREATE,
        }
    ),
    Role.USER: frozenset(
        {
            Permission.AUTH_SESSION,
            Permission.PROFILE_READ_UPDATE_SELF,
            Permission.HOME_PARTICIPANT,
            Permission.RECIPES_READ_WEEK_GATED,
            Permission.CONTENT_SKILLS_TIPS_READ,
            Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES,
        }
    ),
    Role.CLIENT: frozenset(
        {
            Permission.AUTH_SESSION,
            Permission.PROFILE_READ_UPDATE_SELF,
            Permission.RECIPES_READ_PROGRAM_FULL,
            Permission.CONTENT_SKILLS_TIPS_READ,
            Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES,
            # Stubbed for Phase 2 CLIENT invite UI; not granted in Phase 1 handlers.
        }
    ),
}


def permissions_for_role(role: Role | str) -> frozenset[Permission]:
    normalized = Role(role) if not isinstance(role, Role) else role
    return ROLE_PERMISSIONS[normalized]


def has_permission(role: Role | str, permission: Permission | str) -> bool:
    perm = Permission(permission) if not isinstance(permission, Permission) else permission
    return perm in permissions_for_role(role)
