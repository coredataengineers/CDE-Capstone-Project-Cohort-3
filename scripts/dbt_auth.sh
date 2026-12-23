#!/usr/bin/env bash

# Configure Snowflake dbt key-pair authentication.

export CDEBITE_DBT_PRIVATE_KEY_PATH="$HOME/.config/cdebite/keys/cdebite_dbt_key.p8"

# Check that the private key exists.
if [[ ! -r "$CDEBITE_DBT_PRIVATE_KEY_PATH" ]]; then
    echo "Error: Snowflake private key is missing or unreadable."
    return 1
fi

# Securely request the private key passphrase.
read -rsp "Enter dbt private key passphrase: " \
    DBT_ENV_SECRET_CDEBITE_KEY_PASSPHRASE

echo

export DBT_ENV_SECRET_CDEBITE_KEY_PASSPHRASE

echo "dbt authentication variables configured."

# How to run the code

#source ~/CDE-Capstone-Project-Cohort-3/scripts/dbt_auth.sh