#!bin/bash

cd frappe-bench

if bench list-apps | grep -qw "crm"; then
    echo "CRM app already installed. Starting bench..."
    bench start
else
    # Use containers instead of localhost
    bench set-mariadb-host mariadb
    bench set-redis-cache-host redis://redis:6379
    bench set-redis-queue-host redis://redis:6379
    bench set-redis-socketio-host redis://redis:6379

    # Remove redis, watch from Procfile
    sed -i '/redis/d' ./Procfile
    sed -i '/watch/d' ./Procfile

    printf "frappe\ncrm\n" > sites/apps.txt
    ./env/bin/pip install -e apps/crm
    ./env/bin/pip install -e apps/frappe
    bench build --app crm

    bench new-site crm.localhost \
        --force \
        --mariadb-root-password 123 \
        --admin-password admin \
        --mariadb-user-host-login-scope='%'

    bench --site crm.localhost install-app crm
    bench --site crm.localhost set-config developer_mode 1
    bench --site crm.localhost set-config mute_emails 0
    bench --site crm.localhost set-config server_script_enabled 1
    bench --site crm.localhost clear-cache
    bench use crm.localhost

    bench start
fi