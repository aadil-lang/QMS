import { configureStore } from '@reduxjs/toolkit';
import uiReducer from './features/uiSlice';
import uploadReducer from './features/uploadSlice';
import historyReducer from './features/historySlice';

export const store = configureStore({
  reducer: {
    ui: uiReducer,
    upload: uploadReducer,
    history: historyReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
