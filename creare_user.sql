-- Se ruleaza in psql, conectat cu utilizatorul cosmo.
CREATE USER brunch_user;

-- Parola se introduce la rulare si nu se salveaza in acest fisier.
\password brunch_user

CREATE DATABASE brunch_bloom OWNER brunch_user;
