import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';
import { complaintsApi } from '../api/complaintsApi';

// ─── Pipeline Steps ───────────────────────────────────────────────────────────
export type UploadStep =
  | 'idle'
  | 'uploading'
  | 'extracting'
  | 'ai_extraction'
  | 'validation'
  | 'risk'
  | 'summary'
  | 'root_cause'
  | 'capa'
  | 'human_review'
  | 'completed'
  | 'error';

export const PIPELINE_STEPS: { key: UploadStep; label: string; description: string }[] = [
  { key: 'uploading',     label: 'Upload',        description: 'Uploading PDF to server' },
  { key: 'extracting',    label: 'Extract Text',  description: 'Parsing raw text from document' },
  { key: 'ai_extraction', label: 'AI Extraction', description: 'Extracting complaint fields via LLM' },
  { key: 'validation',    label: 'Validation',    description: 'Validating extracted fields' },
  { key: 'risk',          label: 'Risk',          description: 'Classifying complaint severity' },
  { key: 'summary',       label: 'Summary',       description: 'Generating executive summary' },
  { key: 'root_cause',    label: 'Root Cause',    description: 'Inferring probable root causes' },
  { key: 'capa',          label: 'CAPA',          description: 'Recommending corrective actions' },
  { key: 'human_review',  label: 'Human Review',  description: 'Routing for human decision' },
  { key: 'completed',     label: 'Completed',     description: 'Analysis complete' },
];

const ACTIVE_STEPS: UploadStep[] = [
  'uploading','extracting','ai_extraction','validation',
  'risk','summary','root_cause','capa','human_review',
];

// ─── AI Analysis Types ────────────────────────────────────────────────────────
export interface AIAnalysis {
  extracted_fields: {
    complaint_type: string;
    description: string;
    severity: string;
    batch_number: string;
    manufacturing_date: string;
    expiry_date: string;
    customer_name?: string;
    customer_email?: string;
    customer_phone?: string;
    customer_organization?: string;
    customer_address?: string;
    product_name?: string;
    complaint_date?: string;
  } | null;
  validation_result: {
    valid: boolean;
    missing_fields: string[];
    validation_errors: string[];
    issues: string[];
  } | null;
  risk_assessment: {
    risk_level: string;
    confidence: number;
    reasoning: string;
  } | null;
  summary: { summary: string } | null;
  root_cause: {
    probable_root_causes: string[];
    reasoning: string;
    confidence: number;
  } | null;
  capa: {
    corrective_actions: string[];
    preventive_actions: string[];
    reasoning?: string;
  } | null;
  human_review: {
    needs_human_review: boolean;
    review_reason?: string;
    review_priority?: string;
  } | null;
  complaint: any | null;
}

// ─── Form Field (tracks AI-filled vs user-edited) ─────────────────────────────
export type FieldSource = 'empty' | 'ai' | 'user';

export interface FormField {
  value: string;
  source: FieldSource;
}

export interface ComplaintFormState {
  customer_name: FormField;
  customer_email: FormField;
  customer_phone: FormField;
  customer_organization: FormField;
  customer_address: FormField;
  product_name: FormField;
  batch_number: FormField;
  manufacturing_date: FormField;
  expiry_date: FormField;
  complaint_type: FormField;
  description: FormField;
  severity: FormField;
  source: FormField;
  complaint_date: FormField;
}

const emptyField = (value = ''): FormField => ({ value, source: 'empty' });
const aiField = (value: string): FormField => ({ value: value ?? '', source: value ? 'ai' : 'empty' });

// ─── State ────────────────────────────────────────────────────────────────────
interface UploadState {
  // Source selection
  complaintSource: 'pdf' | 'email';
  emailSubject: string;
  emailBody: string;

  // Pipeline
  currentStep: UploadStep;
  loading: boolean;
  error: string | null;

  // AI Results
  analysis: AIAnalysis | null;

  // Editable form (tracked per field)
  form: ComplaintFormState;

  // After submit
  submittedComplaintId: string | null;
}

const initialForm: ComplaintFormState = {
  customer_name:     emptyField(),
  customer_email:    emptyField(),
  customer_phone:    emptyField(),
  customer_organization: emptyField(),
  customer_address:  emptyField(),
  product_name:      emptyField(),
  batch_number:      emptyField(),
  manufacturing_date: emptyField(),
  expiry_date:       emptyField(),
  complaint_type:    emptyField(),
  description:       emptyField(),
  severity:          emptyField(),
  source:            emptyField('PDF'),
  complaint_date:    emptyField(),
};

const initialState: UploadState = {
  complaintSource: 'pdf',
  emailSubject: '',
  emailBody: '',
  currentStep: 'idle',
  loading: false,
  error: null,
  analysis: null,
  form: initialForm,
  submittedComplaintId: null,
};

// ─── Async Thunk: simulate step progression while waiting for API ─────────────
export const runPipelineSimulation = createAsyncThunk(
  'upload/simulate',
  async (formData: FormData, { dispatch, rejectWithValue }) => {
    try {
      // Start cycling through steps while the real API processes
      const stepDelays: Partial<Record<UploadStep, number>> = {
        uploading:     400,
        extracting:    800,
        ai_extraction: 1200,
        validation:    600,
        risk:          900,
        summary:       700,
        root_cause:    800,
        capa:          700,
        human_review:  500,
      };

      // Kick off step animation but also fire the real API call simultaneously
      const apiCall = complaintsApi.upload(formData);

      for (const step of ACTIVE_STEPS.slice(0, -1)) { // all except 'human_review'
        dispatch(uploadSlice.actions.setStep(step));
        await new Promise(r => setTimeout(r, stepDelays[step] ?? 500));
      }

      // Now we await the real API — by this point it should be nearly done
      dispatch(uploadSlice.actions.setStep('human_review'));
      const response = await apiCall;

      dispatch(uploadSlice.actions.setStep('completed'));
      return response.data;
    } catch (err: any) {
      let errorMessage = 'The AI pipeline failed. Please try again.';
      const detail = err.response?.data?.detail;
      
      if (typeof detail === 'string') {
        errorMessage = detail;
      } else if (Array.isArray(detail)) {
        errorMessage = detail.map((d: any) => d.msg || JSON.stringify(d)).join(', ');
      }

      return rejectWithValue(errorMessage);
    }
  }
);

// ─── Slice ────────────────────────────────────────────────────────────────────
export const uploadSlice = createSlice({
  name: 'upload',
  initialState,
  reducers: {
    setComplaintSource: (state, action: PayloadAction<'pdf' | 'email'>) => {
      state.complaintSource = action.payload;
    },
    setEmailSubject: (state, action: PayloadAction<string>) => {
      state.emailSubject = action.payload;
    },
    setEmailBody: (state, action: PayloadAction<string>) => {
      state.emailBody = action.payload;
    },
    setStep: (state, action: PayloadAction<UploadStep>) => {
      state.currentStep = action.payload;
    },
    // Update a single form field — tracks whether user edited it
    setFormField: (state, action: PayloadAction<{ key: keyof ComplaintFormState; value: string; source?: FieldSource }>) => {
      const { key, value, source } = action.payload;
      state.form[key] = {
        value,
        source: source ?? (state.form[key].source === 'ai' ? 'user' : state.form[key].source),
      };
    },
    resetForm: (state) => {
      state.form = initialForm;
    },
    resetUpload: () => initialState,
  },
  extraReducers: (builder) => {
    builder
      .addCase(runPipelineSimulation.pending, (state) => {
        state.loading = true;
        state.error = null;
        state.analysis = null;
        state.currentStep = 'uploading';
      })
      .addCase(runPipelineSimulation.fulfilled, (state, action) => {
        state.loading = false;
        state.currentStep = 'completed';

        const data = action.payload;
        state.analysis = {
          extracted_fields: data.extracted_fields ?? null,
          validation_result: data.validation_result ?? null,
          risk_assessment: data.risk_assessment ?? null,
          summary: data.summary ?? null,
          root_cause: data.root_cause ?? null,
          capa: data.capa ?? null,
          human_review: data.human_review ?? null,
          complaint: data.complaint ?? null,
        };

        // Auto-populate form fields from AI extraction
        const ef = data.extracted_fields;
        if (ef) {
          state.form.customer_name     = aiField(ef.customer_name);
          state.form.customer_email    = aiField(ef.customer_email);
          state.form.customer_phone    = aiField(ef.customer_phone);
          state.form.customer_organization = aiField(ef.customer_organization);
          state.form.customer_address  = aiField(ef.customer_address);
          state.form.product_name      = aiField(ef.product_name);
          state.form.batch_number      = aiField(ef.batch_number);
          state.form.manufacturing_date = aiField(ef.manufacturing_date);
          state.form.expiry_date       = aiField(ef.expiry_date);
          state.form.complaint_type    = aiField(ef.complaint_type);
          state.form.description       = aiField(ef.description);
          state.form.severity          = aiField(ef.severity);
          state.form.complaint_date    = aiField(ef.complaint_date);
        }
      })
      .addCase(runPipelineSimulation.rejected, (state, action) => {
        state.loading = false;
        state.currentStep = 'error';
        state.error = action.payload as string;
      });
  },
});

export const {
  setComplaintSource, setEmailSubject, setEmailBody,
  setStep, setFormField, resetForm, resetUpload,
} = uploadSlice.actions;

export default uploadSlice.reducer;
