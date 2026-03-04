import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { deepResearchApi, DeepResearchRun, ExtractedLink } from './api';

interface DeepResearchState {
  runs: DeepResearchRun[];
  currentRun: DeepResearchRun | null;
  extractedLinks: ExtractedLink[];
  report: string | null;
  logs: string | null;
  loading: boolean;
  error: string | null;
  page: number;
  pageSize: number;
  total: number;
}

const initialState: DeepResearchState = {
  runs: [],
  currentRun: null,
  extractedLinks: [],
  report: null,
  logs: null,
  loading: false,
  error: null,
  page: 1,
  pageSize: 10,
  total: 0,
};

export const fetchDeepResearchRuns = createAsyncThunk(
  'deepResearch/fetchRuns',
  async ({ page, pageSize }: { page?: number; pageSize?: number } = {}) => {
    const response = await deepResearchApi.list(page || 1, pageSize || 10);
    return response;
  }
);

export const fetchDeepResearchRun = createAsyncThunk(
  'deepResearch/fetchRun',
  async (id: string) => {
    const run = await deepResearchApi.get(id);
    return run;
  }
);

export const createDeepResearchRun = createAsyncThunk(
  'deepResearch/create',
  async (data: { name: string; query: string; searchConfig?: object }) => {
    const run = await deepResearchApi.create(data);
    return run;
  }
);

export const deleteDeepResearchRun = createAsyncThunk(
  'deepResearch/delete',
  async (id: string) => {
    await deepResearchApi.delete(id);
    return id;
  }
);

export const fetchExtractedLinks = createAsyncThunk(
  'deepResearch/fetchLinks',
  async (id: string) => {
    const response = await deepResearchApi.getLinks(id);
    return response.extractedLinks || [];
  }
);

export const fetchDeepResearchReport = createAsyncThunk(
  'deepResearch/fetchReport',
  async (id: string) => {
    const response = await deepResearchApi.getReport(id);
    return response.report || '';
  }
);

export const fetchDeepResearchLogs = createAsyncThunk(
  'deepResearch/fetchLogs',
  async (id: string) => {
    const response = await deepResearchApi.getLogs(id);
    return response.logs || '';
  }
);

export const retryDeepResearchRun = createAsyncThunk(
  'deepResearch/retry',
  async (id: string) => {
    const run = await deepResearchApi.retry(id);
    return run;
  }
);

export const reextractDeepResearchLinks = createAsyncThunk(
  'deepResearch/reextractLinks',
  async (id: string) => {
    const result = await deepResearchApi.reextractLinks(id);
    return { id, ...result };
  }
);

const deepResearchSlice = createSlice({
  name: 'deepResearch',
  initialState,
  reducers: {
    clearCurrentRun: (state) => {
      state.currentRun = null;
      state.extractedLinks = [];
      state.report = null;
      state.logs = null;
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchDeepResearchRuns.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchDeepResearchRuns.fulfilled, (state, action) => {
        state.loading = false;
        state.runs = action.payload.items;
        state.page = action.payload.page;
        state.pageSize = action.payload.pageSize;
        state.total = action.payload.total || 0;
      })
      .addCase(fetchDeepResearchRuns.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to fetch runs';
      })
      .addCase(fetchDeepResearchRun.pending, (state) => {
        state.loading = true;
      })
      .addCase(fetchDeepResearchRun.fulfilled, (state, action) => {
        state.loading = false;
        state.currentRun = action.payload;
      })
      .addCase(fetchDeepResearchRun.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to fetch run';
      })
      .addCase(createDeepResearchRun.pending, (state) => {
        state.loading = true;
      })
      .addCase(createDeepResearchRun.fulfilled, (state, action) => {
        state.loading = false;
        state.runs.unshift(action.payload);
      })
      .addCase(createDeepResearchRun.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to create run';
      })
      .addCase(deleteDeepResearchRun.fulfilled, (state, action) => {
        state.runs = state.runs.filter((r) => r.id !== action.payload);
      })
      .addCase(fetchExtractedLinks.fulfilled, (state, action) => {
        state.extractedLinks = action.payload;
      })
      .addCase(fetchDeepResearchReport.fulfilled, (state, action) => {
        state.report = action.payload;
      })
      .addCase(fetchDeepResearchLogs.fulfilled, (state, action) => {
        state.logs = action.payload;
      })
      .addCase(retryDeepResearchRun.pending, (state) => {
        state.loading = true;
      })
      .addCase(retryDeepResearchRun.fulfilled, (state, action) => {
        state.loading = false;
        state.runs.unshift(action.payload);
      })
      .addCase(retryDeepResearchRun.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to retry run';
      })
      .addCase(reextractDeepResearchLinks.pending, (state) => {
        state.loading = true;
      })
      .addCase(reextractDeepResearchLinks.fulfilled, (state, action) => {
        state.loading = false;
        state.extractedLinks = action.payload.extractedLinks || [];
      })
      .addCase(reextractDeepResearchLinks.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || 'Failed to re-extract links';
      });
  },
});

export const { clearCurrentRun, clearError } = deepResearchSlice.actions;
export default deepResearchSlice.reducer;
