from src.utils.file_utils import save_json
from src.metadata.tooling_client import tooling_query

def export_security_model(sf, output_folder):
    """
    Extracts security configurations including Profiles, Permission Sets, 
    Object-Level Permissions, and Field-Level Security.
    """
    security_folder = output_folder / "security"
    security_folder.mkdir(exist_ok=True)

    print("Extracting Security Model metadata...")

    # 1. Profiles
    try:
        # Standard SOQL is used since Profile information is widely queryable
        profiles_query = "SELECT Id, Name, Description, UserLicenseId FROM Profile"
        profiles = sf.query_all(profiles_query).get("records", [])
        save_json(security_folder / "profiles.json", profiles)
        print(f"Downloaded {len(profiles)} Profiles")
    except Exception as e:
        print(f"Failed to download Profiles: {e}")

    # 2. Permission Sets (Includes Profile-to-Permission Set relationship mapping via IsOwnedByProfile)
    try:
        permset_query = "SELECT Id, Name, Label, Description, LicenseId, ProfileId, IsOwnedByProfile FROM PermissionSet"
        permsets = sf.query_all(permset_query).get("records", [])
        save_json(security_folder / "permission_sets.json", permsets)
        print(f"Downloaded {len(permsets)} Permission Sets")
    except Exception as e:
        print(f"Failed to download Permission Sets: {e}")

    # 3. Object Permissions
    try:
        # Retrieves create, read, edit, delete access mapped to Profile/PermissionSet Parent IDs
        obj_perm_query = """
        SELECT Id,
               ParentId,
               SobjectType,
               PermissionsCreate,
               PermissionsRead,
               PermissionsEdit,
               PermissionsDelete
        FROM ObjectPermissions
        """
        obj_perms = sf.query_all(obj_perm_query).get("records", [])
        save_json(security_folder / "object_permissions.json", obj_perms)
        print(f"Downloaded {len(obj_perms)} Object Permission records")
    except Exception as e:
        print(f"Failed to download Object Permissions: {e}")

    # 4. Field Permissions (Field-Level Security)
    try:
        # Retrieves read/edit rights for all fields
        field_perm_query = """
        SELECT Id,
               ParentId,
               SobjectType,
               Field,
               PermissionsRead,
               PermissionsEdit
        FROM FieldPermissions
        """
        field_perms = sf.query_all(field_perm_query).get("records", [])
        save_json(security_folder / "field_permissions.json", field_perms)
        print(f"Downloaded {len(field_perms)} Field Permission records")
    except Exception as e:
        print(f"Failed to download Field Permissions: {e}")

    # 5. User Access Policies (Tooling API object - only available if enabled in Salesforce Setup)
    try:
        user_policy_query = """
        SELECT Id, 
               DeveloperName, 
               MasterLabel, 
               Description
        FROM UserAccessPolicy
        """
        user_policies = tooling_query(sf, user_policy_query).get("records", [])
        save_json(security_folder / "user_access_policies.json", user_policies)
        print(f"Downloaded {len(user_policies)} User Access Policies")
    except Exception as e:
        error_msg = ""
        if hasattr(e, "response") and e.response is not None:
            try:
                err_data = e.response.json()
                if isinstance(err_data, list) and err_data:
                    error_msg = err_data[0].get("message", "")
            except:
                pass
        if "INVALID_TYPE" in error_msg or "is not supported" in error_msg:
            print("User Access Policies are not enabled in this Org (skipping).")
        else:
            print(f"Failed to download User Access Policies: {e}")

    # 6. Permission Set Groups
    try:
        permset_group_query = """
        SELECT Id, 
               DeveloperName, 
               MasterLabel, 
               Description,
               Status
        FROM PermissionSetGroup
        """
        permset_groups = sf.query_all(permset_group_query).get("records", [])
        save_json(security_folder / "permission_set_groups.json", permset_groups)
        print(f"Downloaded {len(permset_groups)} Permission Set Groups")
    except Exception as e:
        print(f"Failed to download Permission Set Groups: {e}")

    # 7. Permission Set Group Components (Associations between groups and permission sets)
    try:
        permset_group_component_query = """
        SELECT Id, 
               PermissionSetGroupId,
               PermissionSetId
        FROM PermissionSetGroupComponent
        """
        permset_group_components = sf.query_all(permset_group_component_query).get("records", [])
        save_json(security_folder / "permission_set_group_components.json", permset_group_components)
        print(f"Downloaded {len(permset_group_components)} Permission Set Group Components")
    except Exception as e:
        print(f"Failed to download Permission Set Group Components: {e}")

    # 8. User Licenses
    try:
        license_query = "SELECT Id, Name, LicenseDefinitionKey, Status FROM UserLicense"
        user_licenses = sf.query_all(license_query).get("records", [])
        save_json(security_folder / "user_licenses.json", user_licenses)
        print(f"Downloaded {len(user_licenses)} User Licenses")
    except Exception as e:
        print(f"Failed to download User Licenses: {e}")

    # 9. Custom Permissions
    try:
        custom_perm_query = """
        SELECT Id, 
               DeveloperName, 
               NamespacePrefix, 
               Description
        FROM CustomPermission
        """
        custom_permissions = sf.query_all(custom_perm_query).get("records", [])
        save_json(security_folder / "custom_permissions.json", custom_permissions)
        print(f"Downloaded {len(custom_permissions)} Custom Permissions")
    except Exception as e:
        print(f"Failed to download Custom Permissions: {e}")

    # 10. Custom Permission Assignments (retrieved via SetupEntityAccess for CustomPermissions)
    try:
        custom_perm_assign_query = """
        SELECT Id, 
               SetupEntityId,
               ParentId,
               SetupEntityType
        FROM SetupEntityAccess
        WHERE SetupEntityType = 'CustomPermission'
        """
        custom_perm_assignments = sf.query_all(custom_perm_assign_query).get("records", [])
        save_json(security_folder / "custom_permission_assignments.json", custom_perm_assignments)
        print(f"Downloaded {len(custom_perm_assignments)} Custom Permission Assignments")
    except Exception as e:
        print(f"Failed to download Custom Permission Assignments: {e}")

    # 11. Roles (UserRole representing role hierarchy)
    try:
        roles_query = "SELECT Id, Name, DeveloperName, ParentRoleId, RollupDescription FROM UserRole"
        roles = sf.query_all(roles_query).get("records", [])
        save_json(security_folder / "roles.json", roles)
        print(f"Downloaded {len(roles)} Roles")
    except Exception as e:
        print(f"Failed to download Roles: {e}")

    # 12. Organization Settings (OWD settings)
    try:
        org_query = """
        SELECT Id, Name, DefaultAccountAccess, DefaultContactAccess, 
            DefaultLeadAccess, DefaultOpportunityAccess, DefaultCaseAccess 
        FROM Organization
        """
        org_settings = sf.query_all(org_query).get("records", [])
        save_json(security_folder / "organization_settings.json", org_settings)
        print("Downloaded Organization OWD settings")
    except Exception as e:
        print(f"Failed to download Organization Settings: {e}")