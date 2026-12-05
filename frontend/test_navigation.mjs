import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();

const errors = [];
const requests = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));
page.on('response', res => {
  if (res.url().includes('/api/')) {
    requests.push({ url: res.url(), status: res.status() });
  }
});

await page.goto('http://localhost:5175/', { waitUntil: 'networkidle' });
await page.waitForTimeout(3000);

console.log('=== HOME PAGE ===');
console.log('URL:', page.url());
console.log('H1:', await page.locator('h1').first().textContent());

// Check sidebar navigation
const navItems = await page.locator('nav button').allTextContents();
console.log('Sidebar nav items:', navItems);

// Click on "Новости сообщества" (Community News)
await page.click('text=Новости сообщества');
await page.waitForTimeout(3000);
console.log('=== COMMUNITY NEWS ===');
console.log('URL:', page.url());
console.log('H1:', await page.locator('h1').first().textContent());

// Go back to Главная
await page.click('text=Дашборд');
await page.waitForTimeout(3000);
console.log('=== BACK TO DASHBOARD ===');
console.log('URL:', page.url());

// Click on Аналитика
await page.click('text=Аналитика');
await page.waitForTimeout(3000);
console.log('=== ANALYTICS ===');
console.log('URL:', page.url());
console.log('H1:', await page.locator('h1').first().textContent());

// Check analytics cards
const statCards = await page.locator('[class*="rounded-[10px]"]').count();
console.log('Stat cards count:', statCards);

// Check for charts
const charts = await page.locator('svg').count();
console.log('SVG charts count:', charts);

// Check for error messages
const errorText = await page.locator('.text-red-700, .text-red-600').first().textContent().catch(() => 'none');
console.log('Error text on analytics:', errorText);

// Go to Источники
await page.click('text=Источники');
await page.waitForTimeout(3000);
console.log('=== SOURCES ===');
console.log('URL:', page.url());
console.log('H1:', await page.locator('h1').first().textContent());

// Check if admin buttons exist
const addSourceBtn = await page.locator('text=Добавить источник').count();
console.log('Add source button count (admin only):', addSourceBtn);

// Go to Настройки
await page.click('text=Настройки');
await page.waitForTimeout(3000);
console.log('=== SETTINGS ===');
console.log('URL:', page.url());
console.log('H1:', await page.locator('h1').first().textContent());

// Check settings tabs
const tabs = await page.locator('section[id]').allTextContents();
console.log('Settings sections:', tabs);

// Check user role from profile dropdown
const profileBtn = await page.locator('[aria-label]').filter({ hasText: /Профиль|Алексей|Тестовый/ }).first();
console.log('Profile button visible:', await profileBtn.isVisible());

// Click profile to see role
await page.click('[aria-expanded]');
await page.waitForTimeout(1000);
const roleText = await page.locator('text=Администратор, text=Аналитик, text=Наблюдатель').first().textContent().catch(() => 'not found');
console.log('User role:', roleText);

console.log('=== CONSOLE ERRORS ===', errors);
console.log('=== API REQUESTS (last 10) ===', JSON.stringify(requests.slice(-10), null, 2));

await browser.close();
