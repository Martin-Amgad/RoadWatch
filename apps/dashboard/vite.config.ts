/// <reference types="vitest/config" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

/** Must match the backend's DASHBOARD_ORIGIN (http://localhost:5173 in local development). */
const DEV_SERVER_PORT = 5173;

export default defineConfig({
  plugins: [react()],
  server: { port: DEV_SERVER_PORT, strictPort: true },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
