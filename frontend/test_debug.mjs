import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext();
await context.clearCookies();
const page = await context.newPage();

const errors = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});

await page.goto('http://localhost:5175/', { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(3000);

// Register
await page.click('text=Регистрация');
await page.waitForTimeout(1000);
const email = 'debug' + Date.now() + '@moodnews.ru';
await page.locator('input[name="email"]').fill(email);
await page.locator('input[name="password"]').fill('TestPass123');
await page.locator('input[name="confirmPassword"]').fill('TestPass123');
await page.locator('input[name="full_name"]').fill('Debug User');
const checkboxes = page.locator('input[type="checkbox"]');
await checkboxes.first().check();
await checkboxes.nth(1).check();
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(5000);

console.log('URL after register:', page.url());
console.log('Title after register:', await page.title());

// Get full page HTML
const html = await page.content();
console.log('HTML length:', html.length);
console.log('HTML snippet:', html.substring(0, 2000));

// Check for key elements
const hasSidebar = await page.locator('[aria-label="Основная навигация"]').count();
console.log('Sidebar nav:', hasSidebar > 0 ? 'YES' : 'no');

const hasHeader = await page.locator('header').count();
console.log('Header:', hasHeader > 0 ? 'YES' : 'no');

const hasMain = await page.locator('main').count();
console.log('Main:', hasMain > 0 ? 'YES' : 'no');

const h1s = await page.locator('h1').allTextContents();
console.log('H1 texts:', h1s);

const allButtons = await page.locator('button').allTextContents();
console.log('All buttons:', allButtons.slice(0, 20));

console.log('Console errors:', errors);

await browser.close();
