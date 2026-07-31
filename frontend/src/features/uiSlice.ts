import { createSlice } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';

interface UIState {
  sidebarOpen: boolean;
  globalError: string | null;
  globalSuccess: string | null;
}

const initialState: UIState = {
  sidebarOpen: true,
  globalError: null,
  globalSuccess: null,
};

export const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    toggleSidebar: (state) => {
      state.sidebarOpen = !state.sidebarOpen;
    },
    setGlobalError: (state, action: PayloadAction<string | null>) => {
      state.globalError = action.payload;
    },
    setGlobalSuccess: (state, action: PayloadAction<string | null>) => {
      state.globalSuccess = action.payload;
    },
    clearNotifications: (state) => {
      state.globalError = null;
      state.globalSuccess = null;
    },
  },
});

export const { toggleSidebar, setGlobalError, setGlobalSuccess, clearNotifications } = uiSlice.actions;
export default uiSlice.reducer;
