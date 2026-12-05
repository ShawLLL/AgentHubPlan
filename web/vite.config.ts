import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 绑 127.0.0.1，与后端同机；strictPort 避免 5173 被占时静默换端口导致 CORS 失配
export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
  },
})
