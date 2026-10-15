# Используем официальный готовый образ, где Node.js и pnpm уже вшиты намертво
FROM node:20-slim

# Включаем встроенный в Node.js менеджер пакетов corepack и активируем pnpm
RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /app

# Копируем файлы зависимостей
COPY package.json pnpm-lock.yaml* pnpm-workspace.yaml* ./


# Устанавливаем пакеты (без ломающих глобальных скриптов)
RUN pnpm install

# Копируем остальной код
COPY . .

EXPOSE 5173

CMD ["pnpm", "dev", "--host"]
