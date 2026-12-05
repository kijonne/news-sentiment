import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();

const errors = [];
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', err => errors.push(err.message));

await page.goto('http://localhost:5174/', { waitUntil: 'networkidle' });
await page.waitForTimeout(3000);

console.log('=== TITLE ===', await page.title());
console.log('=== URL ===', page.url());
console.log('=== CONSOLE ERRORS ===', errors);

const hasLoginBtn = await page.locator('button:has-text("Войти")').count();
console.log('Login button count:', hasLoginBtn);
const hasRegisterLink = await page.locator('text=Регистрация').count();
console.log('Register link count:', hasRegisterLink);

// Try registration
await page.click('text=Регистрация');
await page.waitForTimeout(1000);
console.log('=== AFTER REGISTER CLICK URL ===', page.url());

const emailInput = page.locator('input[name="email"]');
const passInput = page.locator('input[name="password"]');
const confirmInput = page.locator('input[name="confirmPassword"]');
const nameInput = page.locator('input[name="full_name"]');

await emailInput.fill('test@moodnews.ru');
await passInput.fill('TestPass123');
await confirmInput.fill('TestPass123');
await nameInput.fill('Тестовый Пользователь');

// Check consent checkboxes
const privacyCheckbox = page.locator('input[type="checkbox"]').first();
const termsCheckbox = page.locator('input[type="checkbox"]').nth(1);
await privacyCheckbox.check();
await termsCheckbox.check();

await page.waitForTimeout(500);
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(3000);

console.log('=== AFTER REGISTER SUBMIT URL ===', page.url());
console.log('=== AFTER REGISTER SUBMIT TITLE ===', await page.title());
console.log('=== CONSOLE ERRORS AFTER ===', errors);

const errorMsg = await page.locator('.text-red-700, .text-red-600, [class*="text-red"]').count();
console.log('Error messages visible:', errorMsg > 0 ? 'YES' : 'no');

if (errorMsg > 0) {
  const errorText = await page.locator('.text-red-700, .text-red-600, [class*="text-red"]').first().textContent();
  console.log('Error text:', errorText);
}

// Check if logged in - look for user profile or dashboard
const hasDashboard = await page.locator('text=Пульс новостного дня').count();
console.log('Dashboard heading count:', hasDashboard);
const hasProfile = await page.locator('text=Профиль').count();
console.log('Profile text count:', hasProfile);

await browser.close();
