import React, { useState } from 'react'
import ComplaintForm from './components/ComplaintForm'
import AIAssistant from './components/AIAssistant'

export default function App() {
  const [toast, setToast] = useState(null)

  const showToast = (msg) => {
    setToast(msg)
    setTimeout(() => setToast(null), 3000)
  }

  return (
    <div className="app-shell">
      <div className="workspace">
        <ComplaintForm onToast={showToast} />
        <AIAssistant onToast={showToast} />
      </div>
      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}
