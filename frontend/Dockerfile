FROM node:22-alpine AS base

WORKDIR /app

COPY package.json ./
RUN npm install --registry=https://registry.yarnpkg.com --no-audit --no-fund

COPY . .

ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_APP_NAME="CreatorStudio AI"
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_PUBLIC_APP_NAME=$NEXT_PUBLIC_APP_NAME

EXPOSE 3000

CMD ["npm", "run", "dev"]
