FROM node:22-alpine

RUN apk add --no-cache \
    ffmpeg \
    chromium \
    setpriv \
    nss \
    freetype \
    harfbuzz \
    ca-certificates \
    ttf-freefont

ENV PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium-browser

WORKDIR /app

COPY package.json ./
RUN npm install --registry=https://registry.yarnpkg.com --no-audit --no-fund

COPY . .

EXPOSE 3100

CMD ["npm", "run", "serve"]
