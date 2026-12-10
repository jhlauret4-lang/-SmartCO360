import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',testMatch:'ux45.staging.spec.ts',timeout:90000,workers:1,reporter:'list',use:{browserName:'chromium',launchOptions:{executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE},trace:'off',screenshot:'off',video:'off'}});
