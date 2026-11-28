import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { resolve } from 'node:path'
export default defineConfig({ plugins: [react()],
  // Dos páginas: la app y la prueba del escaneo 3D (T-049, /escaneo.html)
  build: { rollupOptions: { input: { main: resolve(__dirname, 'index.html'), escaneo: resolve(__dirname, 'escaneo.html') } } },
  server: { host: true, allowedHosts: true,
  // /api y las imágenes que sirve el backend (fotos de daños N5 e imágenes anotadas N3)
  proxy: Object.fromEntries(['/api', '/frames', '/n3'].map(r => [r, process.env.VITE_BACKEND ?? 'http://localhost:8000'])) } })
