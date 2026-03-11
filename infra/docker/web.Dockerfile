FROM node:22-alpine

WORKDIR /app

COPY package.json ./package.json
COPY apps/web/package.json ./apps/web/package.json
COPY packages/types/package.json ./packages/types/package.json
COPY packages/charts/package.json ./packages/charts/package.json
COPY packages/ui/package.json ./packages/ui/package.json
COPY packages/config/tsconfig.base.json ./packages/config/tsconfig.base.json

RUN npm install

COPY apps/web ./apps/web
COPY packages ./packages

WORKDIR /app/apps/web

CMD ["npm", "run", "dev"]

