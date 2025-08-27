import React, { useEffect, useState } from 'react'
import axios from 'axios'
const API = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
export default function App(){
const [file, setFile] = useState(null)
const [items, setItems] = useState([])
const [busy, setBusy] = useState(false)
const refresh = async () => {
const { data } = await axios.get(`${API}/resumes`)
setItems(data)
}
useEffect(() => { refresh(); const t = setInterval(refresh, 3000); return () => clearInterval(t) }, [])
const submit = async (e) => {
e.preventDefault(); if(!file) return; setBusy(true)
const fd = new FormData(); fd.append('file', file)
await axios.post(`${API}/resumes`, fd, { headers: {'Content-Type':
'multipart/form-data'} })
.catch(err => alert(err.response?.data?.detail || 'Upload failed'))
setBusy(false); setFile(null); refresh()
}
return (
<div style={{maxWidth: 860, margin: '40px auto', fontFamily: 'Inter, system-ui, sans-serif'}}>
<h1>Resume Appearance Scoring</h1>
    <form onSubmit={submit} style={{display:'flex', gap:12,
    alignItems:'center'}}>
    <input type="file" accept="application/pdf"
    onChange={e=>setFile(e.target.files[0])}/>
    <button disabled={!file||busy} type="submit">{busy?
    'Uploading…':'Upload'}</button>
    </form>
    <h2 style={{marginTop:24}}>Recent uploads</h2>
    <table width="100%" cellPadding="8" style={{borderCollapse:'collapse'}}>
    <thead>
    <tr><th align="left">Filename</th><th>Status</th><th>Score</
    th><th>Pages</th><th>Words</th><th>Images</th><th>Whitespace</th></tr>
    </thead>
    <tbody>
    {items.map(it => (
    <tr key={it.id} style={{borderTop:'1px solid #ddd'}}>
    <td>{it.filename}</td>
    <td>{it.status}</td>
    <td>{it.score ?? '—'}</td>
    <td>{it.details?.pages ?? '—'}</td>
    <td>{it.details?.words_total ?? '—'}</td>
    <td>{it.details?.images_total ?? '—'}</td>
    <td>{typeof it.details?.avg_whitespace_ratio === 'number' ?
    Math.round(it.details.avg_whitespace_ratio*100)+'%' : '—'}</td>
    </tr>
    ))}
    </tbody>
    </table>
    <p style={{marginTop:16, color:'#666'}}>API base: {API}</p>
    </div>
)
}