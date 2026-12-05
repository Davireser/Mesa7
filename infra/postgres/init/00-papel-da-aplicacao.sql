-- Papel usado pela aplicação: sem superusuário e sem BYPASSRLS, para o Row Level Security valer.
-- As permissões nas tabelas são dadas pelas migrações; aqui só se cria o login (local).
CREATE ROLE mesa7_app LOGIN PASSWORD 'mesa7_app' NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
