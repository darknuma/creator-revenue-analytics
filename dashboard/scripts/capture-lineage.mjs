import { chromium } from 'playwright-core';
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const page=await browser.newPage({viewport:{width:1600,height:1000}});
await page.goto('http://127.0.0.1:8080',{waitUntil:'networkidle'});
await page.mouse.click(1540,940);
await page.getByText('Select', {exact:true}).waitFor({timeout:10000}).catch(()=>{});
console.log((await page.locator('body').innerText()).slice(-4500));
await page.screenshot({path:'../docs/images/lineage.png',fullPage:true});
await browser.close();
