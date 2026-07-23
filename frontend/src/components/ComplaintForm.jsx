import React from 'react'
import { useDispatch, useSelector } from 'react-redux'
import {
  updateField,
  resetForm,
  saveComplaint,
  analyzeComplaint,
} from '../store/complaintSlice'

const COMPLAINT_SOURCES = ['Email', 'Phone', 'Customer Portal', 'Distributor', 'Field Representative']
const COMPLAINT_TYPES = [
  'Discoloration', 'Contamination', 'Packaging Defect', 'Efficacy Issue',
  'Foreign Particulate', 'Labeling Error', 'Short Shelf Life', 'Other',
]
const SEVERITY_LEVELS = ['Minor', 'Major', 'Critical']
const PRIORITY_LEVELS = ['Low', 'Medium', 'High', 'Urgent']

function Field({ label, name, fields, aiFilled, onChange, type = 'text', options, full, placeholder, unit }) {
  const isAiFilled = aiFilled.includes(name)
  return (
    <div className={`field ${full ? 'full' : ''} ${isAiFilled ? 'ai-filled' : ''}`}>
      <label>{label}</label>
      {type === 'select' ? (
        <select value={fields[name] || ''} onChange={(e) => onChange(name, e.target.value)}>
          <option value="">Select...</option>
          {options.map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
      ) : type === 'textarea' ? (
        <textarea
          value={fields[name] || ''}
          placeholder={placeholder || 'Awaiting AI extraction...'}
          onChange={(e) => onChange(name, e.target.value)}
        />
      ) : (
        <div style={{ position: 'relative' }}>
          <input
            type={type}
            value={fields[name] || ''}
            placeholder={placeholder || 'Awaiting AI extraction...'}
            onChange={(e) => onChange(name, e.target.value)}
          />
        </div>
      )}
    </div>
  )
}

export default function ComplaintForm({ onToast }) {
  const dispatch = useDispatch()
  const { fields, aiFilledKeys, savedComplaint, insights, insightsStatus } = useSelector((s) => s.complaint)

  const handleChange = (key, value) => dispatch(updateField({ key, value }))

  const handleReset = () => dispatch(resetForm())

  const handleSave = async () => {
    try {
      const result = await dispatch(saveComplaint(fields)).unwrap()
      onToast('Complaint saved. Running AI analysis...')
      dispatch(analyzeComplaint(result.id))
    } catch (err) {
      onToast('Could not save complaint - check the backend is running.')
    }
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Log Customer Complaint</h2>
          <div className="panel-subtitle">API &amp; FDF Quality Assurance Module</div>
        </div>
        <span className="badge">{savedComplaint ? savedComplaint.status : 'Pending Triage'}</span>
      </div>

      <div className="section">
        <div className="section-title">1. Origin &amp; Customer Details</div>
        <div className="field-grid">
          <Field label="Complaint Source" name="complaint_source" type="select" options={COMPLAINT_SOURCES}
                 fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Customer Name" name="customer_name" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
        </div>
      </div>

      <div className="section">
        <div className="section-title">2. Product &amp; Batch Identification</div>
        <div className="field-grid">
          <Field label="Product Name" name="product_name" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Product Strength/Grade" name="product_strength" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Batch/Lot Number" name="batch_lot_number" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Manufacturing Date" name="manufacturing_date" type="date" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Expiry Date" name="expiry_date" type="date" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Quantity Affected" name="quantity_affected" type="number" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
        </div>
      </div>

      <div className="section">
        <div className="section-title">3. Complaint Details</div>
        <div className="field-grid">
          <Field label="Complaint Type" name="complaint_type" type="select" options={COMPLAINT_TYPES}
                 fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Complaint Date" name="complaint_date" type="date" fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Detailed Complaint Description" name="detailed_description" type="textarea" full
                 fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
        </div>
      </div>

      <div className="section">
        <div className="section-title">4. Initial Assessment &amp; Priority</div>
        <div className="field-grid">
          <Field label="Initial Severity" name="initial_severity" type="select" options={SEVERITY_LEVELS}
                 fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
          <Field label="Priority" name="priority" type="select" options={PRIORITY_LEVELS}
                 fields={fields} aiFilled={aiFilledKeys} onChange={handleChange} />
        </div>
      </div>

      <div className="form-actions">
        <button className="btn" onClick={handleReset}>Reset Form</button>
        <button className="btn primary" onClick={handleSave}>Save Complaint</button>
      </div>

      {savedComplaint && (
        <div className="section" style={{ marginTop: 24 }}>
          <div className="section-title">AI Insights (bonus features)</div>
          {insightsStatus === 'loading' && <div className="progress-status">Running completeness check, risk classification, root cause / CAPA suggestion, summary, and duplicate detection...</div>}
          {insights && (
            <div className="insights-grid">
              <div className="insight-card">
                <h4>Completeness Check</h4>
                <p>{insights.completeness.score}% complete
                  {insights.completeness.missing_fields?.length > 0 &&
                    ` - missing: ${insights.completeness.missing_fields.join(', ')}`}
                </p>
                {insights.completeness.explanation && <p style={{ marginTop: 6, color: 'var(--text-dim)' }}>{insights.completeness.explanation}</p>}
              </div>
              <div className="insight-card">
                <h4>AI Risk Classification</h4>
                <span className={`risk-pill risk-${insights.risk_classification.level}`}>{insights.risk_classification.level}</span>
                <p>{insights.risk_classification.reasoning}</p>
              </div>
              <div className="insight-card">
                <h4>Root Cause Suggestion</h4>
                <p>{insights.root_cause_suggestion}</p>
              </div>
              <div className="insight-card">
                <h4>CAPA Recommendation</h4>
                <p>{insights.capa_recommendation}</p>
              </div>
              <div className="insight-card">
                <h4>Complaint Summary</h4>
                <p>{insights.summary}</p>
              </div>
              <div className="insight-card">
                <h4>Duplicate Complaint Detection</h4>
                <p>
                  {insights.duplicate_matches?.length
                    ? insights.duplicate_matches.map((m) => `#${m.id.slice(0, 8)} (${Math.round(m.similarity * 100)}% match)`).join(', ')
                    : 'No likely duplicates found among existing complaints.'}
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
