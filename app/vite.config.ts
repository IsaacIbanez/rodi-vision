import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({ plugins: [react()], server: { host: true, allowedHosts: true,
  // /api y las imágenes que sirve el backend (fotos de daños N5 e imágenes anotadas N3)
  proxy: Object.fromEntries(['/api', '/frames', '/n3'].map(r => [r, process.env.VITE_BACKEND ?? 'http://localhost:8000'])) } })
