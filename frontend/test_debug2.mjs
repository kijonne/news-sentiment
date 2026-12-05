import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext();
await context.clearCookies();
const page = await context.newPage();

const errors = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));

await page.goto('http://localhost:5175/', { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(2000);

// Register
await page.click('text=Регистрация');
await page.waitForTimeout(1000);
const email = 'e2e' + Date.now() + '@moodnews.ru';
await page.locator('input[name="email"]').fill(email);
await page.locator('input[name="password"]').fill('TestPass123');
await page.locator('input[name="confirmPassword"]').fill('TestPass123');
await page.locator('input[name="full_name"]').fill('E2E Test');
const checkboxes = page.locator('input[type="checkbox"]');
await checkboxes.first().check();
await checkboxes.nth(1).check();
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(10000);

console.log('URL after register:', page.url());
console.log('Title after register:', await page.title());

// Check page structure
const hasSidebar = await page.locator('[aria-label="Основная навигация"]').count();
console.log('Sidebar nav:', hasSidebar > 0 ? 'YES' : 'no');

const hasHeader = await page.locator('header').count();
console.log('Header:', hasHeader > 0 ? 'YES' : 'no');

const hasMain = await page.locator('main').count();
console.log('Main:', hasMain > 0 ? 'YES' : 'no');

const h1s = await page.locator('h1').allTextContents();
console.log('H1 texts:', h1s);

const navButtons = await page.locator('nav button, [role="button"]').allTextContents();
console.log('Nav/all buttons:', navButtons.slice(0, 15));

// Check if still showing register page
const createBtn = await page.locator('button:has-text("Создать аккаунт")').count();
console.log('Still showing register form:', createBtn > 0 ? 'YES' : 'no');

// Check for loading state
const loader = await page.locator('.animate-spin').count();
console.log('Loading spinner:', loader > 0 ? 'YES' : 'no');

// Get body text
const bodyText = await page.locator('body').textContent();
console.log('Body text (first 500):', bodyText ? bodyText.substring(0, 500) : 'none');

console.log('Console errors:', errors);

await browser.close();
