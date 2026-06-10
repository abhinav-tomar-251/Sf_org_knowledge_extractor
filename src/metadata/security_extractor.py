from src.utils.file_utils import save_json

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

    # 2. Permission Sets
    try:
        permset_query = "SELECT Id, Name, Label, Description, LicenseId FROM PermissionSet"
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