\getenv app_password RECRUTEMENT_DB_PASSWORD

SELECT format('CREATE ROLE recrutement_app LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'recrutement_app')
\gexec

SELECT 'CREATE DATABASE recrutement OWNER recrutement_app'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'recrutement')
\gexec
