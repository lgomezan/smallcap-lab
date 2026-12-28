FROM node:22-trixie-slim AS node

FROM mcr.microsoft.com/devcontainers/python:3.13-trixie
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# Local PostgreSQL. No password, so none has to be committed: it listens only on this container's
# loopback address (Debian's default), and its port is never published.
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17 \
 && rm -rf /var/lib/apt/lists/* \
 && sed -i '1i host all scl 127.0.0.1/32 trust' /etc/postgresql/17/main/pg_hba.conf \
 && service postgresql start \
 && su postgres -c "createuser --superuser scl && createdb --owner scl smallcaplab" \
 && service postgresql stop
