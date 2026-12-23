# Assign the pipeline role to the pipeline service user.
resource "snowflake_grant_account_role" "pipeline_user" {
  role_name = snowflake_account_role.pipeline.name
  user_name = snowflake_service_user.pipeline.name
}

# Assign the dbt role to the dbt service user.
resource "snowflake_grant_account_role" "dbt_user" {
  role_name = snowflake_account_role.dbt.name
  user_name = snowflake_service_user.dbt.name
}

# Establish the administrative role hierarchy.
resource "snowflake_grant_account_role" "pipeline_to_sysadmin" {
  role_name        = snowflake_account_role.pipeline.name
  parent_role_name = "SYSADMIN"
}

resource "snowflake_grant_account_role" "dbt_to_sysadmin" {
  role_name        = snowflake_account_role.dbt.name
  parent_role_name = "SYSADMIN"
}