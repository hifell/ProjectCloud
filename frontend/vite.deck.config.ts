import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Config sementara khusus take screenshot deck: proxy Gold API diarahkan ke 8090
// karena port 8080 dipakai proses lain di mesin ini.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api-gold': {
        target: 'http://127.0.0.1:8090',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api-gold/, ''),
      },
      '/api-predict': {
        target: 'http://127.0.0.1:8081',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api-predict/, ''),
      },
    },
  },
})
