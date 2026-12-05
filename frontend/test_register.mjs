import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();

const errors = [];
const requests = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));
page.on('requestfailed', req => requests.push({ url: req.url(), failure: req.failure()?.errorText }));
page.on('response', res => {
  if (res.url().includes('/api/')) {
    requests.push({ url: res.url(), status: res.status() });
  }
});

await page.goto('http://localhost:5177/', { waitUntil: 'networkidle' });
await page.waitForTimeout(2000);

console.log('=== ON LOGIN PAGE ===');
console.log('URL:', page.url());

// Click register
await page.click('text=Регистрация');
await page.waitForTimeout(1000);
console.log('=== AFTER REGISTER CLICK ===');
console.log('URL:', page.url());

// Fill registration form
const emailInput = page.locator('input[name="email"]');
const passInput = page.locator('input[name="password"]');
const confirmInput = page.locator('input[name="confirmPassword"]');
const nameInput = page.locator('input[name="full_name"]');

await emailInput.fill('testuser' + Date.now() + '@moodnews.ru');
await passInput.fill('TestPass123');
await confirmInput.fill('TestPass123');
await nameInput.fill('Тестовый Пользователь');

const checkboxes = page.locator('input[type="checkbox"]');
console.log('Checkboxes count:', await checkboxes.count());
await checkboxes.first().check();
await checkboxes.nth(1).check();

await page.waitForTimeout(500);
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(5000);

console.log('=== AFTER REGISTER SUBMIT ===');
console.log('URL:', page.url());
console.log('Title:', await page.title());
console.log('Console errors:', errors);
console.log('API requests:', JSON.stringify(requests, null, 2));

// Check for error messages
const errorText = await page.locator('.text-red-700, .text-red-600, [class*="text-red"]').first().textContent().catch(() => 'none');
console.log('Error text:', errorText);

// Check if logged in
const hasLogout = await page.locator('text=Выйти').count();
console.log('Logout button count:', hasLogout);
const hasDashboard = await page.locator('h1').count();
console.log('H1 count:', hasDashboard);

const h1Texts = [];
for (let i = 0; i < hasDashboard; i++) {
  h1Texts.push(await page.locator('h1').nth(i).textContent());
}
console.log('H1 texts:', h1Texts);

await browser.close();
