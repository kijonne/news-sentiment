import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext();
await context.clearCookies();
const page = await context.newPage();

const errors = [];
const failedRequests = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));
page.on('response', async res => {
  if (res.url().includes('/api/')) {
    const body = await res.text().catch(() => '');
    console.log(`API: ${res.status()} ${res.url()}`);
    if (res.status() >= 400) {
      failedRequests.push({ url: res.url(), status: res.status(), body: body.substring(0, 200) });
    }
  }
});

await page.goto('http://localhost:5177/', { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(2000);

console.log('=== LOGIN PAGE ===');
console.log('URL:', page.url());
console.log('Title:', await page.title());

// Check login form elements
const loginEmail = await page.locator('input[id="email"]').count();
const loginPass = await page.locator('input[id="password"]').count();
const loginBtn = await page.locator('button:has-text("Войти")').count();
const registerLink = await page.locator('text=Регистрация').count();
console.log('Login form - email input:', loginEmail, 'password input:', loginPass, 'login button:', loginBtn, 'register link:', registerLink);

// Try login first (maybe user already registered)
await page.click('text=Регистрация');
await page.waitForTimeout(1000);
console.log('=== REGISTER PAGE ===');
console.log('URL:', page.url());

// Register new user
const email = 'e2e' + Date.now() + '@moodnews.ru';
await page.locator('input[name="email"]').fill(email);
await page.locator('input[name="password"]').fill('TestPass123');
await page.locator('input[name="confirmPassword"]').fill('TestPass123');
await page.locator('input[name="full_name"]').fill('E2E Test User');
const checkboxes = page.locator('input[type="checkbox"]');
console.log('Checkboxes count:', await checkboxes.count());
await checkboxes.first().check();
await checkboxes.nth(1).check();
await page.waitForTimeout(500);
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(10000);

console.log('=== AFTER REGISTER ===');
console.log('URL:', page.url());
console.log('Title:', await page.title());

// Check if still on register page
const stillRegister = await page.locator('button:has-text("Создать аккаунт")').count();
console.log('Still on register page:', stillRegister > 0 ? 'YES' : 'no');

// Check for error
const errorMsg = await page.locator('.text-red-700, .text-red-600, [class*="text-red"]').first().textContent().catch(() => 'none');
console.log('Error message:', errorMsg);

// Check dashboard elements
const hasSidebar = await page.locator('[aria-label="Основная навигация"]').count();
console.log('Sidebar:', hasSidebar > 0 ? 'YES' : 'no');

const h1s = await page.locator('h1').allTextContents();
console.log('H1 texts:', h1s);

console.log('=== FAILED API REQUESTS ===', JSON.stringify(failedRequests, null, 2));
console.log('=== CONSOLE ERRORS ===', errors);

await browser.close();
