import React, { useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { extractFromText, extractFromFile, sendChatMessage } from '../store/complaintSlice'

export default function AIAssistant({ onToast }) {
  const dispatch = useDispatch()
  const { extraction, savedComplaint, chatMessages, chatStatus } = useSelector((s) => s.complaint)

  const fileInputRef = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [pasteOpen, setPasteOpen] = useState(false)
  const [pasteText, setPasteText] = useState('')
  const [chatInput, setChatInput] = useState('')

  const handleFiles = async (files) => {
    const file = files?.[0]
    if (!file) return
    try {
      await dispatch(extractFromFile(file)).unwrap()
    } catch {
      onToast('Extraction failed - check the backend and GROQ_API_KEY are set up.')
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    handleFiles(e.dataTransfer.files)
  }

  const submitPastedText = async () => {
    if (!pasteText.trim()) return
    try {
      await dispatch(extractFromText(pasteText)).unwrap()
      setPasteOpen(false)
      setPasteText('')
    } catch {
      onToast('Extraction failed - check the backend and GROQ_API_KEY are set up.')
    }
  }

  const submitChat = () => {
    if (!chatInput.trim() || !savedComplaint) return
    dispatch(sendChatMessage({ complaintId: savedComplaint.id, message: chatInput }))
    setChatInput('')
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span>✨</span> AI Complaint Intake Assistant
          </h2>
        </div>
        <span className="badge beta">BETA</span>
      </div>

      {!pasteOpen ? (
        <>
          <div
            className={`dropzone ${dragging ? 'dragging' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <div>⬆️</div>
            Drag &amp; drop complaint document here<br />
            or <span className="link">click to browse</span>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt,.eml"
              style={{ display: 'none' }}
              onChange={(e) => handleFiles(e.target.files)}
            />
          </div>

          <div className="or-divider">OR</div>

          <button className="paste-btn" onClick={() => setPasteOpen(true)}>
            📋 Paste Complaint Text / Email
          </button>
        </>
      ) : (
        <div className="section">
          <textarea
            style={{ width: '100%', minHeight: 140 }}
            placeholder="Paste the complaint email or message text here..."
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
          />
          <div className="form-actions">
            <button className="btn" onClick={() => setPasteOpen(false)}>Cancel</button>
            <button className="btn primary" onClick={submitPastedText}>Extract Details</button>
          </div>
        </div>
      )}

      <div className="info-note">
        ⓘ Supported formats: PDF, DOCX, TXT, EML — Max file size: 10MB
      </div>

      {extraction.status !== 'idle' && (
        <div className="assistant-block">
          <div className="progress-label">
            <span>Extraction Progress</span>
            <span>{extraction.progress}%</span>
          </div>
          <div className="progress-bar-track">
            <div className="progress-bar-fill" style={{ width: `${extraction.progress}%` }} />
          </div>
          <div className="progress-status">{extraction.message}</div>
        </div>
      )}

      <div className="assistant-block">
        <div className="assistant-label">AI Assistant</div>
        <div className="chat-log">
          {chatMessages.length === 0 && (
            <div className="chat-bubble">
              <span className="chat-icon">🤖</span>
              <span>
                {savedComplaint
                  ? 'Complaint saved. Ask me anything about it - severity reasoning, similar past complaints, next steps, etc.'
                  : 'Upload a complaint document or paste text above. I will automatically extract the details and populate the form for you.'}
              </span>
            </div>
          )}
          {chatMessages.map((m) => (
            <div key={m.id} className={`chat-bubble ${m.role}`}>
              <span className="chat-icon">{m.role === 'user' ? '🙂' : '🤖'}</span>
              <span>{m.content}</span>
            </div>
          ))}
        </div>
        <div className="chat-input-row">
          <input
            placeholder={savedComplaint ? 'Ask me anything about this complaint...' : 'Save a complaint first to chat about it'}
            value={chatInput}
            disabled={!savedComplaint}
            onChange={(e) => setChatInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && submitChat()}
          />
          <button className="send-btn" onClick={submitChat} disabled={!savedComplaint || chatStatus === 'loading'}>➤</button>
        </div>
      </div>

      <div className="disclaimer">AI responses may contain errors. Please verify information.</div>
    </div>
  )
}
