import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'tests',workers:1,use:{baseURL:process.env.FRONTEND_URL||'http://localhost:4200',launchOptions:{executablePath:process.env.CHROMIUM_PATH||undefined,args:['--no-sandbox']},viewport:{width:1440,height:1000}},reporter:'list'});
