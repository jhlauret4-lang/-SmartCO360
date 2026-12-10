import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',testMatch:'ux45.staging.spec.ts',timeout:90000,workers:1,reporter:'list',use:{browserName:'chromium',trace:'off',screenshot:'off',video:'off'}});
