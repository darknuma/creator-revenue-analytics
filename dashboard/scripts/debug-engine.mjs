import {chromium} from 'playwright-core';
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const page=await browser.newPage();
page.on('console',m=>console.log(m.type(),m.text().slice(0,800)));
page.on('pageerror',e=>console.log('ERROR',e.message));
await page.goto('http://127.0.0.1:3001',{waitUntil:'networkidle'});
console.log(await page.evaluate(async()=>{
 const db=window[Symbol.for('EVIDENCE_QUERY_ENGINE')];
 if(!db)return 'No engine';
 return await Promise.race([(async()=>{
  const version=await db.getVersion(); const conn=await db.connect();
  const tables=await conn.query('select count(*) as n, min(pipeline_date) as first_date, max(pipeline_date) as last_date from revenue.coverage');
  return {version,tables:tables.toArray().map(x=>x.toJSON())};
 })(),new Promise(r=>setTimeout(()=>r({timeout:true,keys:Object.keys(db)}),10000))]);
}));
console.log('RESOURCES',await page.evaluate(()=>performance.getEntriesByType('resource').filter(x=>/wasm|worker|parquet/.test(x.name)).map(x=>({name:x.name,size:x.transferSize,duration:x.duration}))));
await browser.close();
