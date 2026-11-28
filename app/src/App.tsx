import { useState } from 'react'
export default function App() {
  const [url, setUrl] = useState<string>()
  return (
    <div style={{ fontFamily: 'sans-serif', padding: 16 }}>
      <h1>Rodi Vision</h1>
      <input type="file" accept="image/*" capture="environment"
        onChange={e => { const f = e.target.files?.[0]; if (f) setUrl(URL.createObjectURL(f)) }} />
      {url && <img src={url} style={{ width: '100%', marginTop: 12 }} />}
    </div>
  )
}
