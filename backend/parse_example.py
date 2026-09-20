import requests

# --- Настройка заголовков ---
# Кастомный User-Agent с указанием проекта и ссылкой на страницу правообладателей.
# СМИ в своих логах будут видеть, кто именно собирает данные.
headers = {
    "User-Agent": "Mozilla/5.0 (compatible; MyNewsBot/1.0; +http://mynewssite.ru)"
}

# --- Запрос с передачей headers ---
# Кастомный User-Agent передаётся через параметр headers,
# чтобы запрос выглядел как от бота проекта МойНовостнойСайт.
response = requests.get("https://rbc.ru", headers=headers)
print(response.text)
