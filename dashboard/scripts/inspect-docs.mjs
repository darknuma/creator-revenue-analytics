import { chromium } from 'playwright-core';
const browser = await chromium.launch({headless:true, executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const page = await browser.newPage({viewport:{width:1600,height:1000}});
await page.goto('http://127.0.0.1:8080', {waitUntil:'networkidle'});
console.log((await page.locator('body').innerText()).slice(0,5000));
console.log(await page.getByRole('button').evaluateAll(els=>els.map(e=>({text:e.textContent,title:e.title,aria:e.getAttribute('aria-label')}))));
await page.screenshot({path:'../docs/images/dbt-docs.png',fullPage:true});
await browser.close();
