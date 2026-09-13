FROM node:20-slim

WORKDIR /app

# Устанавливаем pnpm глобально
RUN npm install -g pnpm

# ФИКС: Создаем конфигурационный файл для pnpm, чтобы явно разрешить сборку esbuild
RUN echo "allowBuilds:" > pnpm-workspace.yaml && \
    echo "  esbuild: true" >> pnpm-workspace.yaml

COPY package.json ./

ENV PNPM_CONFIG_STRICT_DEP_BUILDS=false

# Запускаем установку без лишних флагов — pnpm прочитает созданный конфиг выше
RUN pnpm install

COPY . .

EXPOSE 5173

CMD ["pnpm", "run", "dev", "--host"]
