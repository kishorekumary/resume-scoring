FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build
FROM node:20-alpine
WORKDIR /app
COPY --from=build /app /app
ENV HOST=0.0.0.0 PORT=5173
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]