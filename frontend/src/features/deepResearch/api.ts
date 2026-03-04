import { http } from '@/lib/http';

export interface DeepResearchRun {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'timeout';
  query: string;
  interactionId?: string;
  searchConfig?: {
    targetSourceCount?: number;
    allowedSources?: string[];
    excludeSources?: string[];
  };
  resultText?: string;
  extractedLinks?: ExtractedLink[] | Record<string, unknown>;
  logs?: string;
  createdAt: string;
  startedAt?: string;
  completedAt?: string;
  error?: string;
}

export interface ExtractedLink {
  url: string;
  title?: string;
  relevanceScore?: number;
}

export interface DeepResearchReport {
  name: string;
  report: string;
}

export interface DeepResearchLogs {
  status: string;
  logs: string;
}

export const deepResearchApi = {
  list: async (page = 1, pageSize = 10): Promise<{ items: DeepResearchRun[]; total: number; page: number; pageSize: number }> => {
    return http<{ items: DeepResearchRun[]; total: number; page: number; pageSize: number }>(`/deep-research?page=${page}&pageSize=${pageSize}`);
  },

  get: async (id: string): Promise<DeepResearchRun> => {
    return http<DeepResearchRun>(`/deep-research/${id}`);
  },

  create: async (data: { name: string; query: string; searchConfig?: object }): Promise<DeepResearchRun> => {
    return http<DeepResearchRun>('/deep-research', { method: 'POST', body: JSON.stringify(data) });
  },

  delete: async (id: string): Promise<void> => {
    await http(`/deep-research/${id}`, { method: 'DELETE' });
  },

  getLinks: async (id: string): Promise<{ extractedLinks: ExtractedLink[] }> => {
    return http<{ extractedLinks: ExtractedLink[] }>(`/deep-research/${id}/links`);
  },

  getReport: async (id: string): Promise<DeepResearchReport> => {
    return http<DeepResearchReport>(`/deep-research/${id}/report`);
  },

  getLogs: async (id: string): Promise<DeepResearchLogs> => {
    return http<DeepResearchLogs>(`/deep-research/${id}/logs`);
  },

  retry: async (id: string): Promise<DeepResearchRun> => {
    return http<DeepResearchRun>(`/deep-research/${id}/retry`, { method: 'POST' });
  },

  reextractLinks: async (id: string): Promise<{ success: boolean; extractedLinksCount: number; crawlJobsCreated: number; extractedLinks: ExtractedLink[] }> => {
    return http<{ success: boolean; extractedLinksCount: number; crawlJobsCreated: number; extractedLinks: ExtractedLink[] }>(`/deep-research/${id}/reextract-links`, { method: 'POST' });
  },
};
