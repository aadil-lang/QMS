import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';
import { complaintsApi, type ListComplaintsParams } from '../api/complaintsApi';

interface HistoryState {
  items: any[];
  total: number;
  page: number;
  size: number;
  loading: boolean;
  error: string | null;
  filters: {
    search: string;
    status: string;
    severity: string;
    sort_by: string;
    sort_desc: boolean;
  };
  dashboardStats: {
    total: number;
    critical: number;
    pendingReview: number;
    loading: boolean;
  };
}

const initialState: HistoryState = {
  items: [],
  total: 0,
  page: 1,
  size: 20,
  loading: false,
  error: null,
  filters: {
    search: '',
    status: '',
    severity: '',
    sort_by: 'created_at',
    sort_desc: true,
  },
  dashboardStats: {
    total: 0,
    critical: 0,
    pendingReview: 0,
    loading: false,
  },
};

export const fetchComplaints = createAsyncThunk(
  'history/fetchComplaints',
  async (params: ListComplaintsParams, { rejectWithValue }) => {
    try {
      const response = await complaintsApi.list(params);
      return response.data;
    } catch (err: any) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to fetch complaints');
    }
  }
);

export const fetchDashboardStats = createAsyncThunk(
  'history/fetchDashboardStats',
  async (_, { rejectWithValue }) => {
    try {
      return await complaintsApi.getDashboardStats();
    } catch (err: any) {
      return rejectWithValue('Failed to fetch stats');
    }
  }
);

export const historySlice = createSlice({
  name: 'history',
  initialState,
  reducers: {
    setPage: (state, action: PayloadAction<number>) => {
      state.page = action.payload;
    },
    setFilters: (state, action: PayloadAction<Partial<HistoryState['filters']>>) => {
      state.filters = { ...state.filters, ...action.payload };
      state.page = 1;
    },
    clearFilters: (state) => {
      state.filters = initialState.filters;
      state.page = 1;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchComplaints.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchComplaints.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload.items || [];
        state.total = action.payload.total || 0;
      })
      .addCase(fetchComplaints.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(fetchDashboardStats.pending, (state) => {
        state.dashboardStats.loading = true;
      })
      .addCase(fetchDashboardStats.fulfilled, (state, action) => {
        state.dashboardStats = { ...action.payload, loading: false };
      })
      .addCase(fetchDashboardStats.rejected, (state) => {
        state.dashboardStats.loading = false;
      });
  },
});

export const { setPage, setFilters, clearFilters } = historySlice.actions;
export default historySlice.reducer;
