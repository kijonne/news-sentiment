import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext();
await context.clearCookies();
const page = await context.newPage();

const errors = [];
const apiCalls = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));
page.on('response', async res => {
  if (res.url().includes('/api/')) {
    try {
      const body = await res.text().catch(() => '');
      apiCalls.push({ url: res.url(), status: res.status(), body: body.substring(0, 150) });
    } catch {}
  }
});

const port = '5174';

async function waitForUrl(pattern) {
  await page.waitForURL(url => url.includes(pattern), { timeout: 15000 });
}

async function takeNote(label) {
  const url = page.url();
  const title = await page.title().catch(() => '?');
  console.log(`\n=== ${label} ===`);
  console.log(`URL: ${url}`);
  console.log(`Title: ${title}`);
}

// === 1. Страница входа ===
await page.goto(`http://localhost:${port}/`, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(2000);
await takeNote('1. START PAGE');

const loginBtn = await page.locator('button:has-text("Войти")').count();
const registerLink = await page.locator('text=Регистрация').count();
console.log('Login page - login btn:', loginBtn, 'register link:', registerLink);

// === 2. Регистрация ===
await page.click('text=Регистрация');
await page.waitForTimeout(1000);
await takeNote('2. REGISTER PAGE');

const emailInput = page.locator('input[name="email"]');
const passInput = page.locator('input[name="password"]');
const confirmInput = page.locator('input[name="confirmPassword"]');
const nameInput = page.locator('input[name="full_name"]');

const testEmail = 'e2e' + Date.now() + '@moodnews.ru';
await emailInput.fill(testEmail);
await passInput.fill('TestPass123');
await confirmInput.fill('TestPass123');
await nameInput.fill('E2E Test User');

const checkboxes = page.locator('input[type="checkbox"]');
console.log('Checkboxes count:', await checkboxes.count());
await checkboxes.first().check();
await checkboxes.nth(1).check();

await page.waitForTimeout(500);
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(8000);
await takeNote('3. AFTER REGISTER SUBMIT');

const stillRegister = await page.locator('button:has-text("Создать аккаунт")').count();
console.log('Still on register page:', stillRegister > 0 ? 'YES (BUG)' : 'no (OK)');

// === 3. Главная страница ===
const h1s = await page.locator('h1').allTextContents();
console.log('H1 texts:', h1s);

const sidebarItems = await page.locator('nav [role="button"], nav a, nav button').allTextContents();
console.log('Sidebar items:', sidebarItems.slice(0, 15));

// === 4. Переход в Аналитику ===
await page.click('text=Аналитика');
await page.waitForTimeout(3000);
await takeNote('4. ANALYTICS PAGE');

const analyticsH1 = await page.locator('h1').first().textContent().catch(() => 'none');
console.log('Analytics H1:', analyticsH1);

const charts = await page.locator('svg').count();
console.log('Charts (SVG) count:', charts);

const analyticsErrors = await page.locator('.text-red-700, .text-red-600, [class*="text-red"]').count();
console.log('Error elements on analytics:', analyticsErrors);

// === 5. Переход в Источники ===
await page.click('text=Источники');
await page.waitForTimeout(3000);
await takeNote('5. SOURCES PAGE');

const sourcesH1 = await page.locator('h1').first().textContent().catch(() => 'none');
console.log('Sources H1:', sourcesH1);

const addSourceBtn = await page.locator('text=Добавить источник').count();
console.log('Add source button (admin):', addSourceBtn > 0 ? 'YES' : 'no (not admin or missing)');

// === 6. Переход в Настройки ===
await page.click('text=Настройки');
await page.waitForTimeout(3000);
await takeNote('6. SETTINGS PAGE');

const settingsH1 = await page.locator('h1').first().textContent().catch(() => 'none');
console.log('Settings H1:', settingsH1);

const settingsSections = await page.locator('section[id]').allTextContents();
console.log('Settings sections:', settingsSections);

// === 7. Переход в Новости сообщества ===
await page.click('text=Новости сообщества');
await page.waitForTimeout(3000);
await takeNote('7. COMMUNITY PAGE');

const communityH1 = await page.locator('h1').first().textContent().catch(() => 'none');
console.log('Community H1:', communityH1);

// === 8. Вернуться на Главную и проверить детальную новость ===
await page.click('text=Дашборд');
await page.waitForTimeout(3000);
await takeNote('8. BACK TO HOME');

// Попробуем кликнуть на заголовок первой новости (должна быть ссылка на /news/:id)
const firstArticleLink = page.locator('article a').first();
const linkCount = await page.locator('article a').count();
console.log('Article links count:', linkCount);

if (linkCount > 0) {
  const href = await firstArticleLink.getAttribute('href');
  console.log('First article link href:', href);
  // Кликаем на заголовок новости
  await firstArticleLink.click();
  await page.waitForTimeout(3000);
  await takeNote('9. NEWS DETAIL PAGE');
  
  const detailH1 = await page.locator('h1').first().textContent().catch(() => 'none');
  console.log('News detail H1:', detailH1);
  
  const backBtn = await page.locator('text=К новостной ленте').count();
  const openOrig = await page.locator('text=Открыть оригинал').count();
  console.log('Back button:', backBtn > 0 ? 'YES' : 'no');
  console.log('Open original button:', openOrig > 0 ? 'YES' : 'no');
  
  // Кнопка назад
  await page.click('text=К новостной ленте');
  await page.waitForTimeout(2000);
  await takeNote('10. AFTER BACK FROM NEWS');
}

// === 9. Проверка уведомлений (toast) ===
await page.click('text=Настройки');
await page.waitForTimeout(2000);
// Попробуем изменить тему
const themeButtons = await page.locator('[role="button"]').filter({ has: page.locator('svg, span, div') });
// Просто проверим, что тост-контейнер есть
const toastContainer = await page.locator('[aria-label="Уведомления"]').count();
console.log('Toast container present:', toastContainer > 0 ? 'YES' : 'no');

// === 10. Выход ===
// Открываем профиль в хедере
const profileBtn = await page.locator('[aria-expanded="false"]').filter({ has: page.locator('img, span') }).first();
console.log('Profile button visible:', await profileBtn.isVisible());

if (await profileBtn.isVisible()) {
  await profileBtn.click();
  await page.waitForTimeout(1000);
  const logoutBtn = await page.locator('text=Выйти из аккаунта').count();
  console.log('Logout button in profile:', logoutBtn > 0 ? 'YES' : 'no');
  
  if (logoutBtn > 0) {
    await page.click('text=Выйти из аккаунта');
    await page.waitForTimeout(3000);
    await takeNote('11. AFTER LOGOUT');
    
    const loginAgain = await page.locator('button:has-text("Войти")').count();
    console.log('Back to login page:', loginAgain > 0 ? 'YES' : 'no');
  }
}

console.log('\n=== CONSOLE ERRORS ===', errors.length > 0 ? errors : 'none');
console.log('\n=== API CALLS (last 20) ===', JSON.stringify(apiCalls.slice(-20), null, 2));

await browser.close();
