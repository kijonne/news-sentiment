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

const port = '5174';

// === 1. Регистрация и вход ===
await page.goto(`http://localhost:${port}/register`, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(2000);

const regEmail = 'detail' + Date.now() + '@moodnews.ru';
await page.locator('input[name="email"]').fill(regEmail);
await page.locator('input[name="password"]').fill('TestPass123');
await page.locator('input[name="confirmPassword"]').fill('TestPass123');
await page.locator('input[name="full_name"]').fill('Detail User');
const regCheckboxes = page.locator('input[type="checkbox"]');
await regCheckboxes.first().check();
await regCheckboxes.nth(1).check();
await page.waitForTimeout(500);
await page.click('button:has-text("Создать аккаунт")');
await page.waitForTimeout(8000);

console.log('=== AFTER REGISTER ===');
console.log('URL:', page.url());
console.log('Title:', await page.title());

// === 2. Детальная страница новости ===
await page.goto(`http://localhost:${port}/news/1065`, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(3000);
console.log('\n=== NEWS DETAIL PAGE ===');
console.log('URL:', page.url());

const detailH1 = await page.locator('h1').first().textContent().catch(() => 'none');
console.log('H1:', detailH1);

const backBtn = await page.locator('text=К новостной ленте').count();
const openOrig = await page.locator('text=Открыть оригинал').count();
console.log('Back button:', backBtn > 0 ? 'YES' : 'no');
console.log('Open original button:', openOrig > 0 ? 'YES' : 'no');

const articleTitle = await page.locator('text=В США удивились угрозам Эстонии').count();
console.log('Article title visible:', articleTitle > 0 ? 'YES' : 'no');

const sentimentNeutral = await page.locator('text=Нейтральный').count();
console.log('Sentiment "Нейтральный":', sentimentNeutral > 0 ? 'YES' : 'no');

const sourceName = await page.locator('text=Lenta.ru Main').count();
console.log('Source "Lenta.ru Main":', sourceName > 0 ? 'YES' : 'no');

// Кнопка назад
await page.click('text=К новостной ленте');
await page.waitForTimeout(2000);
console.log('After back URL:', page.url());

// === 3. Детальная страница несуществующей новости ===
await page.goto(`http://localhost:${port}/news/999999`, { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(2000);
console.log('\n=== NEWS 404 PAGE ===');
console.log('URL:', page.url());
const notFoundH1 = await page.locator('h1').first().textContent().catch(() => 'none');
console.log('H1:', notFoundH1);

// === 4. Мобильная версия ===
console.log('\n=== MOBILE VIEW TEST ===');
const mobileContext = await browser.newContext({
  viewport: { width: 375, height: 812 },
  userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'
});
const mobilePage = await mobileContext.newPage();
const mobileErrors = [];
mobilePage.on('console', msg => {
  if (msg.type() === 'error') mobileErrors.push(msg.text());
});

await mobilePage.goto(`http://localhost:${port}/login`, { waitUntil: 'domcontentloaded' });
await mobilePage.waitForTimeout(2000);
console.log('Mobile login URL:', mobilePage.url());

const mobileLoginBtn = await mobilePage.locator('button:has-text("Войти")').count();
console.log('Mobile login btn:', mobileLoginBtn > 0 ? 'YES' : 'no');

// Регистрация на мобильном
await mobilePage.click('text=Регистрация');
await mobilePage.waitForTimeout(1000);
const testEmail2 = 'mobile' + Date.now() + '@moodnews.ru';
await mobilePage.locator('input[name="email"]').fill(testEmail2);
await mobilePage.locator('input[name="password"]').fill('TestPass123');
await mobilePage.locator('input[name="confirmPassword"]').fill('TestPass123');
await mobilePage.locator('input[name="full_name"]').fill('Mobile User');
const mobileCheckboxes = mobilePage.locator('input[type="checkbox"]');
await mobileCheckboxes.first().check();
await mobileCheckboxes.nth(1).check();
await mobilePage.waitForTimeout(500);
await mobilePage.click('button:has-text("Создать аккаунт")');
await mobilePage.waitForTimeout(8000);
console.log('Mobile after register URL:', mobilePage.url());

// Гамбургер-меню
const mobileMenuBtn = await mobilePage.locator('[aria-label="Открыть меню"]').count();
console.log('Mobile menu button:', mobileMenuBtn > 0 ? 'YES' : 'no');

if (mobileMenuBtn > 0) {
  await mobilePage.click('[aria-label="Открыть меню"]');
  await mobilePage.waitForTimeout(1000);
  const mobileSidebar = await mobilePage.locator('[role="dialog"]').count();
  console.log('Mobile sidebar dialog:', mobileSidebar > 0 ? 'YES (opens)' : 'no');
  const mobileNavItems = await mobilePage.locator('[role="dialog"] nav button, [role="dialog"] nav a').allTextContents();
  console.log('Mobile nav items:', mobileNavItems.slice(0, 10));
}

// === 5. Клавиатурная навигация ===
console.log('\n=== KEYBOARD NAVIGATION TEST ===');
const kbContext = await browser.newContext();
const kbPage = await kbContext.newPage();
await kbPage.goto(`http://localhost:${port}/login`, { waitUntil: 'domcontentloaded' });
await kbPage.waitForTimeout(2000);

await kbPage.keyboard.press('Tab');
await kbPage.waitForTimeout(300);
const focused1 = await kbPage.evaluate(() => document.activeElement?.tagName + ' #' + document.activeElement?.id + ' type=' + document.activeElement?.type);
console.log('After Tab 1:', focused1);

await kbPage.keyboard.press('Tab');
await kbPage.waitForTimeout(300);
const focused2 = await kbPage.evaluate(() => document.activeElement?.tagName + ' #' + document.activeElement?.id + ' type=' + document.activeElement?.type);
console.log('After Tab 2:', focused2);

await kbPage.keyboard.press('Tab');
await kbPage.waitForTimeout(300);
const focused3 = await kbPage.evaluate(() => document.activeElement?.tagName + ' #' + document.activeElement?.id + ' type=' + document.activeElement?.type);
console.log('After Tab 3:', focused3);

// === 6. Тосты и выход ===
console.log('\n=== TOAST AND LOGOUT TEST ===');
const toastContext = await browser.newContext();
const toastPage = await toastContext.newPage();
await toastPage.goto(`http://localhost:${port}/register`, { waitUntil: 'domcontentloaded' });
await toastPage.waitForTimeout(2000);

const toastEmail = 'toast' + Date.now() + '@moodnews.ru';
await toastPage.locator('input[name="email"]').fill(toastEmail);
await toastPage.locator('input[name="password"]').fill('TestPass123');
await toastPage.locator('input[name="confirmPassword"]').fill('TestPass123');
await toastPage.locator('input[name="full_name"]').fill('Toast User');
const tCheckboxes = toastPage.locator('input[type="checkbox"]');
await tCheckboxes.first().check();
await tCheckboxes.nth(1).check();
await toastPage.click('button:has-text("Создать аккаунт")');
await toastPage.waitForTimeout(8000);

await toastPage.click('text=Настройки');
await toastPage.waitForTimeout(2000);

// Изменить тему
const lightBtn = await toastPage.locator('text=Светлая').first();
if (await lightBtn.isVisible()) {
  await lightBtn.click();
  await toastPage.waitForTimeout(1000);
  const toastCount = await toastPage.locator('[role="status"]').count();
  console.log('Toasts after theme change:', toastCount > 0 ? `YES (${toastCount} toasts)` : '0');
}

// Выйти
const profileBtn = await toastPage.locator('[aria-expanded="false"]').filter({ has: toastPage.locator('img, span') }).first();
if (await profileBtn.isVisible()) {
  await profileBtn.click();
  await toastPage.waitForTimeout(1000);
  const logoutBtn = await toastPage.locator('text=Выйти из аккаунта').count();
  console.log('Logout button:', logoutBtn > 0 ? 'YES' : 'no');
  if (logoutBtn > 0) {
    await toastPage.click('text=Выйти из аккаунта');
    await toastPage.waitForTimeout(3000);
    console.log('After logout URL:', toastPage.url());
    const loginAgain = await toastPage.locator('button:has-text("Войти")').count();
    console.log('Back to login:', loginAgain > 0 ? 'YES' : 'no');
  }
}

console.log('\n=== DESKTOP CONSOLE ERRORS ===', errors.length > 0 ? errors : 'none');
console.log('=== MOBILE CONSOLE ERRORS ===', mobileErrors.length > 0 ? mobileErrors : 'none');

await browser.close();
