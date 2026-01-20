/**
 * ============================================
 * GRINNERS AI - API Client
 * ============================================
 */

import axios, { AxiosInstance, AxiosError } from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - add auth token
api.interceptors.request.use((config) => {
  const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor - handle errors
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      // Clear token and redirect to login
      if (typeof window !== 'undefined') {
        localStorage.removeItem('token');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// ==================== AUTH ====================

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface User {
  id: number;
  email: string;
  name: string | null;
  role: string;
  is_active: boolean;
  quota_used: number;
  quota_limit: number;
  locale: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export const authApi = {
  login: async (credentials: LoginCredentials): Promise<AuthResponse> => {
    const formData = new URLSearchParams();
    formData.append('username', credentials.username);
    formData.append('password', credentials.password);
    
    const response = await api.post<AuthResponse>('/api/token', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    
    // Store token
    localStorage.setItem('token', response.data.access_token);
    
    return response.data;
  },
  
  register: async (data: { email: string; password: string; name?: string }): Promise<User> => {
    const response = await api.post<User>('/api/register', data);
    return response.data;
  },
  
  getMe: async (): Promise<User> => {
    const response = await api.get<User>('/api/me');
    return response.data;
  },
  
  logout: () => {
    localStorage.removeItem('token');
    window.location.href = '/login';
  },
};

// ==================== PROJECTS ====================

export interface Project {
  id: number;
  name: string;
  website_url: string;
  industry: string | null;
  region: string;
  template: string;
  status: string;
  last_analyzed_at: string | null;
  created_at: string;
}

export interface ProjectCreate {
  name: string;
  website_url: string;
  industry?: string;
  region?: string;
  template?: string;
}

export const projectsApi = {
  list: async (): Promise<Project[]> => {
    const response = await api.get<Project[]>('/api/projects');
    return response.data;
  },
  
  get: async (id: number): Promise<Project> => {
    const response = await api.get<Project>(`/api/projects/${id}`);
    return response.data;
  },
  
  create: async (data: ProjectCreate): Promise<Project> => {
    const response = await api.post<Project>('/api/projects', data);
    return response.data;
  },
  
  delete: async (id: number): Promise<void> => {
    await api.delete(`/api/projects/${id}`);
  },
};

// ==================== ANALYSIS ====================

export interface AnalysisRequest {
  project_id: number;
  template?: string;
  report_language?: string;
  max_pages?: number;
  include_competitors?: boolean;
}

export interface AnalysisResponse {
  success: boolean;
  analysis_id: number;
  status: string;
  message: string;
}

export interface AnalysisResult {
  id: number;
  domain: string;
  template: string;
  status: string;
  stage: string | null;
  progress: number;
  seo_score: number | null;
  data: {
    seo: any;
    business_profile: any;
    brand_archetype: any;
    buyer_personas: any[];
    swot: any;
    competitors: any[];
    blue_ocean: any;
    content_strategy: any;
    growth_strategy: any;
    executive_summary: any;
    action_items: any;
  } | null;
  error: string | null;
  created_at: string;
  completed_at: string | null;
}

export const analysisApi = {
  start: async (data: AnalysisRequest): Promise<AnalysisResponse> => {
    const response = await api.post<AnalysisResponse>('/api/analyze', data);
    return response.data;
  },
  
  get: async (id: number): Promise<AnalysisResult> => {
    const response = await api.get<AnalysisResult>(`/api/analyses/${id}`);
    return response.data;
  },
  
  listByProject: async (projectId: number): Promise<AnalysisResult[]> => {
    const response = await api.get<AnalysisResult[]>(`/api/projects/${projectId}/analyses`);
    return response.data;
  },
  
  share: async (id: number, expiresDays?: number, requireEmail?: boolean): Promise<{ share_url: string; expires_at: string }> => {
    const response = await api.post(`/api/analyses/${id}/share`, {
      expires_days: expiresDays || 7,
      require_email: requireEmail || false,
    });
    return response.data;
  },
};

// ==================== CONTENT ====================

export interface ContentGenerateRequest {
  project_id?: number;
  content_type: string;
  prompt: string;
  tone?: string;
  language?: string;
}

export interface GeneratedContent {
  id: number;
  content_type: string;
  title: string | null;
  content: string | any;
  status: string;
  created_at: string;
}

export const contentApi = {
  generate: async (data: ContentGenerateRequest): Promise<{ success: boolean; content_id: number; status: string }> => {
    const response = await api.post('/api/content/generate', data);
    return response.data;
  },
  
  get: async (id: number): Promise<GeneratedContent> => {
    const response = await api.get<GeneratedContent>(`/api/content/${id}`);
    return response.data;
  },
};

// ==================== VISUALS ====================

export interface VisualGenerateRequest {
  project_id?: number;
  visual_type: string;
  prompt: string;
  style?: string;
  aspect_ratio?: string;
}

export interface GeneratedVisual {
  id: number;
  visual_type: string;
  image_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
}

export const visualsApi = {
  generate: async (data: VisualGenerateRequest): Promise<{ success: boolean; visual_id: number; status: string }> => {
    const response = await api.post('/api/visuals/generate', data);
    return response.data;
  },
  
  get: async (id: number): Promise<GeneratedVisual> => {
    const response = await api.get<GeneratedVisual>(`/api/visuals/${id}`);
    return response.data;
  },
};

// ==================== CHAT ====================

export interface ChatRequest {
  conversation_id?: number;
  analysis_id?: number;
  message: string;
}

export interface ChatResponse {
  conversation_id: number;
  response: {
    content: string;
    citations: { section: string; relevance: number }[];
    confidence: number;
  };
}

export const chatApi = {
  send: async (data: ChatRequest): Promise<ChatResponse> => {
    const response = await api.post<ChatResponse>('/api/chat', data);
    return response.data;
  },
};

// ==================== DASHBOARD ====================

export interface DashboardStats {
  stats: {
    projects: number;
    analyses: number;
    content_generated: number;
    quota_used: number;
    quota_limit: number;
  };
  recent_analyses: {
    id: number;
    domain: string;
    status: string;
    seo_score: number | null;
    created_at: string;
  }[];
  recommendations: {
    id: number;
    title: string;
    category: string;
    priority: string;
  }[];
}

export const dashboardApi = {
  getStats: async (): Promise<DashboardStats> => {
    const response = await api.get<DashboardStats>('/api/dashboard');
    return response.data;
  },
};

// ==================== ADMIN ====================

export interface AdminStats {
  users: { total: number; active: number };
  analyses: { total: number; completed: number };
  content_generated: number;
  recent_activity: { action: string; user_id: number; created_at: string }[];
}

export interface AdminUser {
  id: number;
  email: string;
  name: string | null;
  role: string;
  is_active: boolean;
  quota_used: number;
  quota_limit: number;
  created_at: string;
  last_login_at: string | null;
}

export const adminApi = {
  getStats: async (): Promise<AdminStats> => {
    const response = await api.get<AdminStats>('/api/admin/stats');
    return response.data;
  },
  
  getUsers: async (): Promise<AdminUser[]> => {
    const response = await api.get<AdminUser[]>('/api/admin/users');
    return response.data;
  },
  
  updateUser: async (id: number, data: Partial<AdminUser>): Promise<{ success: boolean }> => {
    const response = await api.put(`/api/admin/users/${id}`, data);
    return response.data;
  },
  
  getActivityLog: async (limit?: number): Promise<any[]> => {
    const response = await api.get('/api/admin/activity', { params: { limit } });
    return response.data;
  },
};

// ==================== SHARED ====================

export const sharedApi = {
  getReport: async (token: string): Promise<any> => {
    const response = await api.get(`/api/shared/${token}`);
    return response.data;
  },
};

export default api;
