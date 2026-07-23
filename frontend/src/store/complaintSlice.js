import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import * as api from '../api/client'

const emptyFields = {
  complaint_source: '',
  customer_name: '',
  product_name: '',
  product_strength: '',
  batch_lot_number: '',
  manufacturing_date: '',
  expiry_date: '',
  quantity_affected: '',
  quantity_unit: 'kg',
  complaint_type: '',
  complaint_date: '',
  detailed_description: '',
  initial_severity: '',
  priority: '',
}

export const extractFromText = createAsyncThunk(
  'complaint/extractFromText',
  async (text) => {
    const { data } = await api.extractText(text)
    return data.fields
  }
)

export const extractFromFile = createAsyncThunk(
  'complaint/extractFromFile',
  async (file) => {
    const { data } = await api.extractFile(file)
    return data.fields
  }
)

export const saveComplaint = createAsyncThunk(
  'complaint/saveComplaint',
  async (fields) => {
    const { data } = await api.createComplaint(fields)
    return data
  }
)

export const analyzeComplaint = createAsyncThunk(
  'complaint/analyzeComplaint',
  async (complaintId) => {
    const { data } = await api.analyzeComplaint(complaintId)
    return data
  }
)

export const sendChatMessage = createAsyncThunk(
  'complaint/sendChatMessage',
  async ({ complaintId, message }) => {
    const { data } = await api.chat(complaintId, message)
    return data
  }
)

const initialState = {
  fields: emptyFields,
  aiFilledKeys: [],
  extraction: { status: 'idle', progress: 0, message: '' },
  savedComplaint: null,
  insights: null,
  insightsStatus: 'idle',
  chatMessages: [],
  chatStatus: 'idle',
  error: null,
}

const complaintSlice = createSlice({
  name: 'complaint',
  initialState,
  reducers: {
    updateField(state, action) {
      const { key, value } = action.payload
      state.fields[key] = value
      state.aiFilledKeys = state.aiFilledKeys.filter((k) => k !== key)
    },
    resetForm(state) {
      state.fields = { ...emptyFields }
      state.aiFilledKeys = []
      state.extraction = { status: 'idle', progress: 0, message: '' }
      state.savedComplaint = null
      state.insights = null
      state.chatMessages = []
    },
    setExtractionProgress(state, action) {
      state.extraction.progress = action.payload
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(extractFromText.pending, (state) => {
        state.extraction = { status: 'loading', progress: 5, message: 'Analyzing pasted text...' }
      })
      .addCase(extractFromFile.pending, (state) => {
        state.extraction = { status: 'loading', progress: 10, message: 'Reading document...' }
      })
      .addCase(saveComplaint.fulfilled, (state, action) => {
        state.savedComplaint = action.payload
      })
      .addCase(analyzeComplaint.pending, (state) => {
        state.insightsStatus = 'loading'
      })
      .addCase(analyzeComplaint.fulfilled, (state, action) => {
        state.insightsStatus = 'done'
        state.insights = action.payload
      })
      .addCase(analyzeComplaint.rejected, (state, action) => {
        state.insightsStatus = 'error'
        state.error = action.error?.message
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.chatStatus = 'loading'
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.chatStatus = 'done'
        state.chatMessages = action.payload.history
      })
      .addCase(sendChatMessage.rejected, (state) => {
        state.chatStatus = 'error'
      })
      .addMatcher(
        (action) => [extractFromText.fulfilled.type, extractFromFile.fulfilled.type].includes(action.type),
        (state, action) => {
          const filled = []
          for (const [key, value] of Object.entries(action.payload || {})) {
            if (value !== null && value !== undefined && value !== '' && key in state.fields) {
              state.fields[key] = value
              filled.push(key)
            }
          }
          state.aiFilledKeys = filled
          state.extraction = {
            status: 'done',
            progress: 100,
            message: `Extraction complete - ${filled.length} field(s) populated. Please review before saving.`,
          }
        }
      )
      .addMatcher(
        (action) => [extractFromText.rejected.type, extractFromFile.rejected.type].includes(action.type),
        (state, action) => {
          state.extraction = {
            status: 'error',
            progress: 0,
            message: action.error?.message || 'Extraction failed. You can still fill the form manually.',
          }
        }
      )
  },
})

export const { updateField, resetForm, setExtractionProgress } = complaintSlice.actions
export default complaintSlice.reducer
