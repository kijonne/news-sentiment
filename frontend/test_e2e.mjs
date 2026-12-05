import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext();
// Clear storage to start fresh
await context.clearCookies();

const page = await context.newPage();

const errors = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));

await page.goto('http://localhost:5175/', { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(3000);

console.log('=== URL ===', page.url());
console.log('=== TITLE ===', await page.title());

// Check what's on the page - login or dashboard?
const loginBtn = await page.locator('button:has-text("Войти")').count();
const dashboardH1 = await page.locator('h1').count();
console.log('Login button:', loginBtn > 0 ? 'YES' : 'no');
console.log('H1 count:', dashboardH1);

if (loginBtn > 0) {
  console.log('=== NOT LOGGED IN - need to login first ===');
  // Register a new user
  await page.click('text=Регистрация');
  await page.waitForTimeout(1000);
  
  const email = 'e2e' + Date.now() + '@moodnews.ru';
  await page.locator('input[name="email"]').fill(email);
  await page.locator('input[name="password"]').fill('TestPass123');
  await page.locator('input[name="confirmPassword"]').fill('TestPass123');
  await page.locator('input[name="full_name"]').fill('E2E Test User');
  
  const checkboxes = page.locator('input[type="checkbox"]');
  await checkboxes.first().check();
  await checkboxes.nth(1).check();
  
  await page.click('button:has-text("Создать аккаунт")');
  await page.waitForTimeout(5000);
  
  console.log('=== AFTER REGISTER URL ===', page.url());
  console.log('=== AFTER REGISTER TITLE ===', await page.title());
}

const h1Text = await page.locator('h1').first().textContent().catch(() => 'no h1');
console.log('=== H1 ===', h1Text);

// Now test navigation
const navButtons = await page.locator('nav button').all();
console.log('Nav buttons count:', navButtons.length);
for (let i = 0; i < navButtons.length; i++) {
  const text = await navButtons[i].textContent();
  console.log(`  Nav ${i}:`, text.trim());
}

// Test clicking on analytics
try {
  await page.click('text=Аналитика');
  await page.waitForTimeout(3000);
  console.log('=== ANALYTICS URL ===', page.url());
  console.log('=== ANALYTICS H1 ===', await page.locator('h1').first().textContent().catch(() => 'none'));
  
  const charts = await page.locator('svg').count();
  console.log('Charts count:', charts);
  
  const errorsOnPage = await page.locator('.text-red-700, .text-red-600').count();
  console.log('Error elements on analytics:', errorsOnPage);
} catch (e) {
  console.log('Analytics click failed:', e.message);
}

// Test sources
try {
  await page.click('text=Источники');
  await page.waitForTimeout(3000);
  console.log('=== SOURCES URL ===', page.url());
  console.log('=== SOURCES H1 ===', await page.locator('h1').first().textContent().catch(() => 'none'));
} catch (e) {
  console.log('Sources click failed:', e.message);
}

// Test settings
try {
  await page.click('text=Настройки');
  await page.waitForTimeout(3000);
  console.log('=== SETTINGS URL ===', page.url());
  console.log('=== SETTINGS H1 ===', await page.locator('h1').first().textContent().catch(() => 'none'));
} catch (e) {
  console.log('Settings click failed:', e.message);
}

console.log('=== CONSOLE ERRORS ===', errors);

await browser.close();
